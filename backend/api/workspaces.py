"""API endpoints for isolated agent workspaces."""

from fastapi import APIRouter, HTTPException

from backend.services.repository_database import get_repository

from backend.services.workspace_database import (
    initialize_workspace_database,
    get_agent_workspace,
    list_agent_workspaces
)

from backend.services.workspace_manager import provision_agent_workspace

from backend.services.agent_workspace_service import AgentWorkspaceError

from backend.services.workspace_paths import (
    validate_agent_workspace,
    WorkspacePathError
)

from backend.services.git_service import GitServiceError


router = APIRouter(
    prefix="/api/workspaces",
    tags=["Agent Workspaces"]
)


@router.post("/project/{project_id}/agent-a", status_code=201)
def create_agent_a(project_id: int):
    """Provision an isolated Agent A workspace."""

    initialize_workspace_database()

    repository = get_repository(project_id)

    if repository is None:
        raise HTTPException(404, "Project repository not found.")

    if get_agent_workspace(repository["id"], "agent_a"):
        raise HTTPException(409, "Agent A workspace already exists.")

    try:
        return provision_agent_workspace(project_id, "agent_a")

    except (AgentWorkspaceError, WorkspacePathError, GitServiceError) as error:
        raise HTTPException(409, str(error)) from error

    except FileExistsError as error:
        raise HTTPException(409, "Workspace directory already exists.") from error


@router.get("/project/{project_id}")
def get_project_workspaces(project_id: int):
    """List all agent workspaces for a project."""

    initialize_workspace_database()

    repository = get_repository(project_id)

    if repository is None:
        raise HTTPException(404, "Project repository not found.")

    return list_agent_workspaces(repository["id"])


@router.get("/project/{project_id}/agent-a")
def get_agent_a(project_id: int):
    """Retrieve Agent A workspace metadata."""

    initialize_workspace_database()

    repository = get_repository(project_id)

    if repository is None:
        raise HTTPException(404, "Project repository not found.")

    workspace = get_agent_workspace(repository["id"], "agent_a")

    if workspace is None:
        raise HTTPException(404, "Agent A workspace not found.")

    try:
        validate_agent_workspace(
            workspace["workspace_path"],
            repository["id"],
            "agent_a"
        )

    except WorkspacePathError as error:
        raise HTTPException(409, "Workspace storage is invalid.") from error

    return workspace


@router.post("/project/{project_id}/agent-b", status_code=201)
def create_agent_b(project_id: int):
    """Provision an isolated Agent B workspace."""

    initialize_workspace_database()

    repository = get_repository(project_id)

    if repository is None:
        raise HTTPException(404, "Project repository not found.")

    if get_agent_workspace(repository["id"], "agent_b"):
        raise HTTPException(409, "Agent B workspace already exists.")

    try:
        return provision_agent_workspace(project_id, "agent_b")

    except (AgentWorkspaceError, WorkspacePathError, GitServiceError) as error:
        raise HTTPException(409, str(error)) from error

    except FileExistsError as error:
        raise HTTPException(409, "Workspace directory already exists.") from error


@router.get("/project/{project_id}/agent-b")
def get_agent_b(project_id: int):
    """Retrieve Agent B workspace metadata."""

    initialize_workspace_database()

    repository = get_repository(project_id)

    if repository is None:
        raise HTTPException(404, "Project repository not found.")

    workspace = get_agent_workspace(repository["id"], "agent_b")

    if workspace is None:
        raise HTTPException(404, "Agent B workspace not found.")

    try:
        validate_agent_workspace(
            workspace["workspace_path"],
            repository["id"],
            "agent_b"
        )

    except WorkspacePathError as error:
        raise HTTPException(409, "Workspace storage is invalid.") from error

    return workspace

from typing import Literal
from pydantic import BaseModel, StrictBool

from backend.services.workspace_reset_service import (
    reset_agent_workspace,
    WorkspaceResetError,
)
from backend.services.agent_commit_service import AgentCommitError
from backend.services.baseline_service import BaselineError
from backend.change_detector.workspace_scanner import WorkspaceScanError


class WorkspaceResetRequest(BaseModel):

    confirmed: StrictBool


@router.post("/project/{project_id}/reset")
def reset_workspace(
    project_id: int,
    request: WorkspaceResetRequest,
    agent: Literal["agent_a", "agent_b"] = "agent_a",
):

    initialize_workspace_database()

    repository = get_repository(project_id)

    if repository is None:
        raise HTTPException(404, "Repository not found.")

    if get_agent_workspace(repository["id"], agent) is None:
        raise HTTPException(404, "Agent workspace not found.")

    try:

        return reset_agent_workspace(
            project_id,
            agent,
            confirmed=request.confirmed,
        )

    except (
        WorkspaceResetError,
        AgentCommitError,
        WorkspacePathError,
        WorkspaceScanError,
        BaselineError,
        GitServiceError,
    ) as error:

        raise HTTPException(409, str(error)) from error

    except OSError as error:

        raise HTTPException(
            409, "Workspace storage operation failed."
        ) from error

