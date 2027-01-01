"""M09 preview, local analysis, and review of recorded evidence."""

import sqlite3
from typing import Annotated

from fastapi import APIRouter, HTTPException, Path
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from backend.resolver.capture import StaleFinding, capture
from backend.resolver.context import ContextError
from backend.resolver.runtime import assess

router = APIRouter(prefix="/api/reasoning/project/{project_id}", tags=["Conflict reasoning"])
Project = Annotated[int, Path(ge=1, le=2**63 - 1)]
Digest = Annotated[str, Field(pattern="^[a-f0-9]{64}$")]


class Selection(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    finding_id: str = Field(pattern="^[a-f0-9]{20}$")
    snapshot: Digest


class Approval(Selection):
    request_hash: Digest
    confirmed: bool


def _response(operation, *args):
    try:
        return JSONResponse(operation(*args), headers={"Cache-Control": "no-store"})
    except StaleFinding as exc:
        raise HTTPException(409, "Evidence changed. Detect conflicts and preview again.") from exc
    except ContextError as exc:
        raise HTTPException(422, str(exc)) from exc
    except LookupError as exc:
        raise HTTPException(404, "Project or reasoning record unavailable.") from exc
    except (OSError, ValueError, sqlite3.Error) as exc:
        raise HTTPException(409, "Unable to verify local evidence.") from exc


@router.post("/preview")
def preview(project_id: Project, selection: Selection):
    return _response(capture, project_id, selection.finding_id, selection.snapshot)


def _run(project_id, approval):
    if approval.confirmed is not True:
        raise ContextError("Explicit confirmation required.")
    request = capture(project_id, approval.finding_id, approval.snapshot)
    if request["request_hash"] != approval.request_hash:
        raise StaleFinding()
    return assess(request)


@router.post("/run")
def run(project_id: Project, approval: Approval):
    return _response(_run, project_id, approval)
