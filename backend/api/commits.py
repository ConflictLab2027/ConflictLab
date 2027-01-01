"""Independent agent commit API."""

from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from backend.services.commit_database import (
    initialize_commit_database,
)

from backend.services.commit_manager import (
    save_independent_commit,
    get_commit_history,
)

from backend.services.repository_database import get_repository
from backend.services.workspace_database import get_agent_workspace
from backend.services.agent_commit_service import AgentCommitError
from backend.services.workspace_paths import WorkspacePathError
from backend.services.git_service import GitServiceError
from backend.services.baseline_service import BaselineError
from backend.change_detector.workspace_scanner import WorkspaceScanError


router = APIRouter(
    prefix="/api/commits",
    tags=["Agent Commits"],
)

AgentName = Literal["agent_a", "agent_b"]


class CommitRequest(BaseModel):

    message: str = Field(min_length=1, max_length=500)


def require_workspace(project_id, agent):

    initialize_commit_database()

    repository = get_repository(project_id)

    if repository is None:
        raise HTTPException(404, "Repository not found.")

    workspace = get_agent_workspace(repository["id"], agent)

    if workspace is None:
        raise HTTPException(404, "Agent workspace not found.")


@router.post("/project/{project_id}", status_code=201)
def create_commit(
    project_id: int,
    request: CommitRequest,
    agent: AgentName = "agent_a",
):

    require_workspace(project_id, agent)

    try:
        return save_independent_commit(
            project_id, agent, request.message
        )

    except (
        AgentCommitError,
        WorkspacePathError,
        GitServiceError,
        BaselineError,
        WorkspaceScanError,
    ) as error:
        raise HTTPException(409, str(error)) from error

    except OSError as error:
        raise HTTPException(
            409, "Workspace storage operation failed."
        ) from error


@router.get("/project/{project_id}")
def commit_history(
    project_id: int,
    agent: AgentName = "agent_a",
):

    require_workspace(project_id, agent)

    try:
        return get_commit_history(project_id, agent)

    except (
        AgentCommitError,
        WorkspacePathError,
        GitServiceError,
    ) as error:
        raise HTTPException(409, str(error)) from error

    except OSError as error:
        raise HTTPException(
            409, "Workspace storage operation failed."
        ) from error
