"""Read-only AST Explorer routes."""

import sqlite3
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Path
from fastapi.responses import JSONResponse

from backend.ast_engine.analysis import AnalysisLimit
from backend.ast_engine.workspace import index_workspace, inspect_file

router = APIRouter(prefix="/api/ast/project/{project_id}", tags=["AST"])
Project = Annotated[int, Path(ge=1, le=2**63 - 1)]
Workspace = Literal["original", "agent_a", "agent_b"]


def _report(operation, *args):
    try:
        return JSONResponse(operation(*args), headers={"Cache-Control": "no-store"})
    except sqlite3.Error as exc:
        raise HTTPException(503, "Workspace registry unavailable.") from exc
    except AnalysisLimit as exc:
        raise HTTPException(422, str(exc)) from exc
    except (ValueError, OSError) as exc:
        raise HTTPException(400, "Workspace or Python file unavailable for analysis.") from exc


@router.get("/index")
def workspace_index(project_id: Project, workspace: Workspace = "original"):
    return _report(index_workspace, project_id, workspace)


@router.get("/file")
def file_report(project_id: Project, path: str, workspace: Workspace = "original"):
    return _report(inspect_file, project_id, workspace, path)
