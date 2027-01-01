"""API endpoints for independent coding agents."""

from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, ConfigDict, StrictBool

from backend.agents.scenarios import CASES, catalog, run_scenario
from backend.agents.application_database import get_application
from backend.agents.application_service import (
    ApplicationRecoveryRequired,
    apply_generation_result,
)

from backend.agents.context_builder import (
    collect_context,
    require_owned_workspace,
)
from backend.services.file_access_service import FileAccessError
from backend.services.workspace_paths import WorkspacePathError
from backend.services.git_service import GitServiceError


router = APIRouter(
    prefix="/api/agents",
    tags=["Coding Agents"],
)


class ContextPreviewRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    workspace_id: str = Field(
        min_length=1,
        max_length=128,
    )

    agent_name: Literal["agent_a", "agent_b"]

    instruction: str = Field(
        min_length=1,
        max_length=4000,
    )


@router.post("/context/preview")
def preview_context(request: ContextPreviewRequest):
    """Preview bounded source context without modifying files."""

    instruction = request.instruction.strip()

    if not instruction:
        raise HTTPException(
            status_code=422,
            detail="Instruction cannot be empty.",
        )

    try:
        require_owned_workspace(
            request.workspace_id,
            request.agent_name,
        )

    except ValueError as error:

        if str(error) == "Workspace does not exist.":
            raise HTTPException(
                status_code=404,
                detail=str(error),
            ) from error

        raise HTTPException(
            status_code=403,
            detail="Agent does not own this workspace.",
        ) from error

    try:
        return collect_context(
            request.workspace_id,
            request.agent_name,
            instruction,
        )

    except (
        FileAccessError,
        WorkspacePathError,
        GitServiceError,
    ) as error:

        raise HTTPException(
            status_code=409,
            detail=str(error),
        ) from error

    except OSError as error:

        raise HTTPException(
            status_code=409,
            detail="Unable to access workspace files.",
        ) from error


# M05: Background agent generation endpoints

import sqlite3

from fastapi import Request, Query

from backend.agents.task_database import (
    create_task,
    get_task,
    list_tasks,
)

from backend.agents.result_database import (
    get_generation_result,
)

from backend.agents.task_lifecycle import (
    TaskLifecycleError,
    request_cancellation,
    fail_task,
)

from backend.agents.task_worker import (
    WorkerCapacityError,
)


class TaskIdentityRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    workspace_id: str = Field(
        min_length=1,
        max_length=128,
    )

    agent_name: Literal["agent_a", "agent_b"]


def verify_workspace_identity(
    workspace_id, agent_name
):

    try:

        return require_owned_workspace(
            workspace_id,
            agent_name,
        )

    except ValueError as error:

        if str(error) == "Workspace does not exist.":

            raise HTTPException(
                404,
                "Workspace does not exist.",
            ) from error

        raise HTTPException(
            403,
            "Agent does not own this workspace.",
        ) from error


def verify_task_identity(
    task_id, workspace_id, agent_name
):

    verify_workspace_identity(
        workspace_id,
        agent_name,
    )

    task = get_task(task_id)

    if task is None:

        raise HTTPException(
            404,
            "Task does not exist.",
        )

    if (
        task["workspace_id"] != workspace_id
        or task["agent_name"] != agent_name
    ):

        raise HTTPException(
            403,
            "Task identity mismatch.",
        )

    return task


@router.post("/tasks", status_code=202)
def submit_generation_task(
    payload: ContextPreviewRequest,
    request: Request,
):
    """Schedule a generation-only agent task."""

    instruction = payload.instruction.strip()

    if not instruction:

        raise HTTPException(
            422,
            "Instruction cannot be empty.",
        )

    verify_workspace_identity(
        payload.workspace_id,
        payload.agent_name,
    )

    worker = getattr(
        request.app.state,
        "agent_worker",
        None,
    )

    if worker is None:

        raise HTTPException(
            503,
            "Agent worker is unavailable.",
        )

    try:

        task = create_task(
            payload.workspace_id,
            payload.agent_name,
            instruction,
        )

    except sqlite3.IntegrityError as error:

        raise HTTPException(
            409,
            "Task conflicts with an existing workspace task.",
        ) from error

    except ValueError as error:

        raise HTTPException(
            409,
            "Unable to create agent task.",
        ) from error

    try:

        worker.submit(task["id"])

    except WorkerCapacityError as error:

        fail_task(
            task["id"],
            "Agent task queue is full.",
        )

        raise HTTPException(
            503,
            "Agent task queue is full.",
        ) from error

    except Exception as error:

        fail_task(
            task["id"],
            "Unable to schedule agent task.",
        )

        raise HTTPException(
            503,
            "Unable to schedule agent task.",
        ) from error

    return {
        "task": get_task(task["id"]),
        "execution_mode": "generation_preview",
        "edits_applied": False,
        "code_executed": False,
    }


@router.get("/tasks/{task_id}")
def retrieve_generation_task(
    task_id: str,
    workspace_id: str = Query(
        min_length=1,
        max_length=128,
    ),
    agent_name: Literal["agent_a", "agent_b"] = Query(),
):

    task = verify_task_identity(
        task_id,
        workspace_id,
        agent_name,
    )

    return {
        "task": task,
        "execution_mode": "generation_preview",
    }


@router.get("/tasks/{task_id}/result")
def retrieve_task_result(
    task_id: str,
    workspace_id: str = Query(
        min_length=1,
        max_length=128,
    ),
    agent_name: Literal["agent_a", "agent_b"] = Query(),
):

    task = verify_task_identity(
        task_id,
        workspace_id,
        agent_name,
    )

    if task["status"] != "completed":

        raise HTTPException(
            409,
            "Generation result is not available.",
        )

    result = get_generation_result(task_id)

    if result is None:

        raise HTTPException(
            404,
            "Generation result not found.",
        )

    # The generation record stays immutable. Reflect its separate application.
    record = application_status(task_id)
    return {
        **result,
        "application": record,
        "edits_applied": record is not None and record["status"] == "applied",
    }


@router.post("/tasks/{task_id}/cancel")
def cancel_generation_task(
    task_id: str,
    payload: TaskIdentityRequest,
):

    verify_task_identity(
        task_id,
        payload.workspace_id,
        payload.agent_name,
    )

    try:

        task = request_cancellation(task_id)

    except TaskLifecycleError as error:

        raise HTTPException(
            409,
            "Task cannot be cancelled in its current state.",
        ) from error

    return {
        "task": task,
        "execution_mode": "generation_preview",
    }


@router.get("/workspaces/{workspace_id}/tasks")
def retrieve_workspace_tasks(
    workspace_id: str,
    request: Request,
    agent_name: Literal["agent_a", "agent_b"] = Query(),
):

    verify_workspace_identity(
        workspace_id,
        agent_name,
    )

    return {
        "workspace_id": workspace_id,
        "agent_name": agent_name,
        "tasks": list_tasks(workspace_id),
        "worker_slots": getattr(getattr(request.app.state, "agent_worker", None),
                                "parallelism", 1),
    }


class ApplicationRequest(TaskIdentityRequest):
    confirmed: StrictBool


def application_status(task_id):
    """Expose durable outcomes without paths to private recovery storage."""
    record = get_application(task_id)
    if record is None:
        return None
    return {key: record[key] for key in (
        "task_id", "status", "edit_count", "manifest", "created_at", "finished_at"
    )}


@router.post("/tasks/{task_id}/apply")
def apply_task_result(task_id: str, payload: ApplicationRequest):
    """Apply the stored proposal only. Never accept replacement content here."""
    try:
        verify_task_identity(task_id, payload.workspace_id, payload.agent_name)
        if not payload.confirmed:
            raise HTTPException(409, "Explicit confirmation required.")
        return apply_generation_result(
            task_id, payload.workspace_id, payload.agent_name, confirmed=payload.confirmed
        )
    except ApplicationRecoveryRequired as error:
        raise HTTPException(409, "Manual recovery required. Inspect local logs.") from error
    except (sqlite3.Error, OSError) as error:
        raise HTTPException(503, "Storage unavailable. Check application status.") from error
    except (ValueError, KeyError, TypeError) as error:
        raise HTTPException(409, "Proposal could not be applied. Check task and recovery state.") from error


@router.get("/scenarios")
def list_scenarios():
    """List the synthetic exercises available in the fixture panel."""
    return {"mode": "fixture", "cases": catalog()}


class ScenarioRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    scenario: str = Field(min_length=1, max_length=48)


@router.post("/scenarios/run")
def run_fixture(payload: ScenarioRequest):
    if payload.scenario not in CASES:
        raise HTTPException(404, "Unknown fixture scenario.")
    try:
        return run_scenario(payload.scenario)
    except (OSError, ValueError) as error:
        raise HTTPException(409, "The fixture could not be verified.") from error
