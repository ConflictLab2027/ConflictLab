"""Stateless candidate generation and review. No repository mutation endpoints."""

import sqlite3
from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from backend.api.reasoning import Digest, Project
from backend.resolver.capture import StaleFinding
from backend.resolver.patches import PatchError, stage
from backend.resolver.resolution import generate, prepare

router = APIRouter(prefix="/api/resolution/project/{project_id}", tags=["Resolution Studio"])


class Preview(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    snapshot: Digest
    feedback: str = Field(default="", max_length=1200)


class Confirmed(Preview):
    plan_hash: Digest
    confirmed: bool


class Generation(Confirmed):
    count: int = Field(default=1, ge=1, le=2)


class Manual(Confirmed):
    patch: str = Field(max_length=262144)


class Decision(Manual):
    candidate_id: Digest
    decision: Literal["approved", "rejected"]


def _respond(project_id, request):
    try:
        if isinstance(request, Confirmed) and not request.confirmed:
            raise PatchError("Explicit confirmation required.")
        info, plan = prepare(project_id, request.snapshot, request.feedback,
                             getattr(request, "plan_hash", None))
        if isinstance(request, Generation):
            result = generate(info, plan, request.count)
        elif isinstance(request, Manual):
            candidate = stage(plan, request.patch)
            if isinstance(request, Decision):
                if candidate["candidate_id"] != request.candidate_id:
                    raise StaleFinding()
                result = {"decision": request.decision, "candidate_id": request.candidate_id,
                          "plan_hash": request.plan_hash, "at": datetime.now(timezone.utc).isoformat(),
                          "merged": False}
            else:
                result = dict(candidate, origin="manual")
        else:
            result = info
        return JSONResponse(result, headers={"Cache-Control": "no-store"})
    except StaleFinding as exc:
        raise HTTPException(409, "Evidence changed. Prepare a fresh preview.") from exc
    except PatchError as exc:
        raise HTTPException(422, str(exc)) from exc
    except (ValueError, OSError, LookupError, sqlite3.Error, RecursionError) as exc:
        raise HTTPException(409, "Unable to verify this resolution safely.") from exc


@router.post("/preview")
def preview(project_id: Project, request: Preview):
    return _respond(project_id, request)


@router.post("/generate")
def candidates(project_id: Project, request: Generation):
    return _respond(project_id, request)


@router.post("/manual")
def manual(project_id: Project, request: Manual):
    return _respond(project_id, request)


@router.post("/decision")
def decision(project_id: Project, request: Decision):
    return _respond(project_id, request)
