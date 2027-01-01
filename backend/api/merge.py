"""Merge Manager. No client-controlled repositories, shell arguments or validation receipts."""
import sqlite3
import subprocess
from typing import Literal

from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, ConfigDict, Field

from backend.api.reasoning import Project, Digest
from backend.api.validation import Review
from backend.merge_engine import service
from backend.resolver.capture import StaleFinding
from backend.resolver.patches import PatchError
from backend.validator.static_checks import ValidationError

router = APIRouter(prefix="/api/merge/project/{project_id}", tags=["Merge Manager"])


class Selection(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    review: Review | None = None
    criteria: str = Field(default="", max_length=3072)


class Version(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    head: str = Field(pattern="^[a-f0-9]{40}$")


class Confirmed(Version):
    confirmed: bool


class Decision(Confirmed):
    selection: Selection
    plan_hash: Digest
    decision: Literal["accept","reject"]


def _call(fn, *args):
    try:
        data = fn(*args)
        if isinstance(data, bytes):
            return Response(data, media_type="application/zip", headers={
                "Cache-Control":"no-store", "Content-Disposition":'attachment; filename="integration.zip"'})
        return JSONResponse(data, headers={"Cache-Control":"no-store"})
    except StaleFinding as exc:
        raise HTTPException(409, "Inputs or integration version changed. Refresh the preview.") from exc
    except (ValidationError, PatchError) as exc:
        raise HTTPException(422, str(exc)) from exc
    except (ValueError, LookupError, OSError, sqlite3.Error, RecursionError, subprocess.SubprocessError) as exc:
        raise HTTPException(409, "Unable to verify integration state. Refresh history before retrying.") from exc


@router.get("/history")
def history(project_id: Project):
    return _call(service.history, project_id)


@router.post("/preview")
def preview(project_id: Project, selection: Selection):
    return _call(service.preview, project_id, selection)


@router.post("/decision")
def decide(project_id: Project, request: Decision):
    return _call(service.decide, project_id, request)


@router.post("/rollback")
def rollback(project_id: Project, request: Confirmed):
    return _call(service.rollback, project_id, request)


@router.post("/export")
def export(project_id: Project, request: Version):
    return _call(service.export, project_id, request.head)
