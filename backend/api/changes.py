"""API endpoints for baseline-relative change detection."""

import sqlite3
from typing import Literal

from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse

from backend.change_detector.structural_service import structural_report

from backend.services.workspace_database import (
    initialize_workspace_database,
    get_agent_workspace,
)

from backend.services.repository_database import get_repository
from backend.services.workspace_paths import WorkspacePathError

from backend.change_detector.addition_detector import (
    detect_file_additions,
)

from backend.change_detector.baseline_comparator import (
    ChangeDetectionError,
)

from backend.change_detector.workspace_scanner import (
    WorkspaceScanError,
)


router = APIRouter(
    prefix="/api/changes",
    tags=["Change Detection"],
)


AgentName = Literal["agent_a", "agent_b"]


@router.get("/project/{project_id}/additions")
def get_file_additions(
    project_id: int,
    agent: AgentName = "agent_a",
):

    initialize_workspace_database()

    repository = get_repository(project_id)

    if repository is None:
        raise HTTPException(
            status_code=404,
            detail="Imported repository not found.",
        )

    workspace = get_agent_workspace(
        repository["id"],
        agent,
    )

    if workspace is None:
        raise HTTPException(
            status_code=404,
            detail="Agent workspace not found.",
        )

    try:
        return detect_file_additions(project_id, agent)

    except (
        ChangeDetectionError,
        WorkspaceScanError,
        WorkspacePathError,
    ) as error:

        raise HTTPException(
            status_code=409,
            detail=str(error),
        ) from error

    except OSError as error:

        raise HTTPException(
            status_code=409,
            detail="Unable to scan workspace safely.",
        ) from error


from backend.change_detector.modification_detector import (
    detect_file_modifications,
)


@router.get("/project/{project_id}/modifications")
def get_file_modifications(
    project_id: int,
    agent: AgentName = "agent_a",
):

    initialize_workspace_database()

    repository = get_repository(project_id)

    if repository is None:
        raise HTTPException(
            status_code=404,
            detail="Imported repository not found.",
        )

    workspace = get_agent_workspace(
        repository["id"],
        agent,
    )

    if workspace is None:
        raise HTTPException(
            status_code=404,
            detail="Agent workspace not found.",
        )

    try:
        return detect_file_modifications(
            project_id,
            agent,
        )

    except (
        ChangeDetectionError,
        WorkspaceScanError,
        WorkspacePathError,
    ) as error:

        raise HTTPException(
            status_code=409,
            detail=str(error),
        ) from error

    except OSError as error:

        raise HTTPException(
            status_code=409,
            detail="Unable to scan workspace safely.",
        ) from error


from backend.change_detector.change_detection_service import (
    detect_all_changes,
)


@router.get("/project/{project_id}/all")
def get_all_changes(
    project_id: int,
    agent: AgentName = "agent_a",
):

    initialize_workspace_database()

    repository = get_repository(project_id)

    if repository is None:
        raise HTTPException(
            status_code=404,
            detail="Imported repository not found.",
        )

    workspace = get_agent_workspace(
        repository["id"],
        agent,
    )

    if workspace is None:
        raise HTTPException(
            status_code=404,
            detail="Agent workspace not found.",
        )

    try:
        return detect_all_changes(
            project_id,
            agent,
        )

    except (
        ChangeDetectionError,
        WorkspaceScanError,
        WorkspacePathError,
    ) as error:

        raise HTTPException(
            status_code=409,
            detail=str(error),
        ) from error

    except OSError as error:

        raise HTTPException(
            status_code=409,
            detail="Unable to scan workspace safely.",
        ) from error


from fastapi import Query

from backend.change_detector.diff_service import (
    get_file_diff,
    DiffServiceError,
)

from backend.change_detector.baseline_content_reader import (
    BaselineContentError,
)

from backend.change_detector.agent_content_reader import (
    AgentContentError,
)

from backend.change_detector.text_diff_engine import (
    TextDiffError,
)

from backend.services.git_service import GitServiceError

from backend.services.file_access_service import FileAccessError


@router.get("/project/{project_id}/diff")
def get_project_file_diff(
    project_id: int,
    path: str = Query(..., min_length=1, max_length=4096),
    agent: AgentName = "agent_a",
    context_lines: int = Query(3, ge=0, le=20),
):
    """Retrieve a verified baseline-relative textual difference."""

    initialize_workspace_database()

    repository = get_repository(project_id)

    if repository is None:
        raise HTTPException(
            status_code=404,
            detail="Imported repository not found.",
        )

    workspace = get_agent_workspace(
        repository["id"],
        agent,
    )

    if workspace is None:
        raise HTTPException(
            status_code=404,
            detail="Agent workspace not created.",
        )

    try:

        return get_file_diff(
            project_id,
            agent,
            path,
            context_lines=context_lines,
        )

    except (
        DiffServiceError,
        BaselineContentError,
        AgentContentError,
        TextDiffError,
        ChangeDetectionError,
        WorkspaceScanError,
        WorkspacePathError,
        GitServiceError,
        FileAccessError,
    ) as error:

        raise HTTPException(
            status_code=409,
            detail=str(error),
        ) from error

    except OSError as error:

        raise HTTPException(
            status_code=409,
            detail="Unable to retrieve file differences safely.",
        ) from error


@router.get("/project/{project_id}/structural")
def get_structural_changes(project_id: int):
    """Compare both independent workspaces with their captured Git baseline."""
    if not 1 <= project_id < 2**63:
        raise HTTPException(422, "Invalid project ID.")
    try:
        return JSONResponse(structural_report(project_id), headers={"Cache-Control": "no-store"})
    except LookupError as exc:
        raise HTTPException(404, "Project baseline unavailable.") from exc
    except (OSError, ValueError, sqlite3.Error) as exc:
        raise HTTPException(409, "Unable to verify the workspace registry or baseline.") from exc
