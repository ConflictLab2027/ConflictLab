"""Read-only repository file explorer API."""

from typing import Literal

from fastapi import APIRouter, HTTPException, Query

from backend.services.repository_database import get_repository
from backend.services.workspace_database import (
    initialize_workspace_database,
    get_agent_workspace
)
from backend.services.file_access_service import FileAccessError
from backend.services.workspace_paths import WorkspacePathError
from backend.services.git_service import GitServiceError
from backend.services.file_tree_service import build_file_tree
from backend.services.file_content_service import read_file_content


router = APIRouter(
    prefix="/api/files",
    tags=["Repository File Explorer"]
)

WorkspaceType = Literal["original", "agent_a", "agent_b"]


def require_workspace(project_id, workspace_type):

    initialize_workspace_database()

    repository = get_repository(project_id)

    if repository is None:
        raise HTTPException(
            status_code=404,
            detail="Project repository not found."
        )

    if workspace_type != "original":

        workspace = get_agent_workspace(
            repository["id"], workspace_type
        )

        if workspace is None:
            raise HTTPException(
                status_code=404,
                detail="Agent workspace not created."
            )


@router.get("/project/{project_id}/tree")
def get_file_tree(
    project_id: int,
    workspace: WorkspaceType = "original"
):

    require_workspace(project_id, workspace)

    try:
        return build_file_tree(project_id, workspace)

    except (FileAccessError, WorkspacePathError, GitServiceError) as error:
        raise HTTPException(400, str(error)) from error

    except OSError as error:
        raise HTTPException(
            409, "Unable to access workspace files."
        ) from error


@router.get("/project/{project_id}/content")
def get_file_content(
    project_id: int,
    path: str = Query(..., min_length=1, max_length=4096),
    workspace: WorkspaceType = "original"
):

    require_workspace(project_id, workspace)

    try:
        return read_file_content(
            project_id, workspace, path
        )

    except (FileAccessError, WorkspacePathError, GitServiceError) as error:
        raise HTTPException(400, str(error)) from error

    except OSError as error:
        raise HTTPException(
            409, "Unable to read workspace file."
        ) from error
