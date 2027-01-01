"""Validation Center accepts only a fresh M10 review, never a path or command."""
import sqlite3
import subprocess
from typing import Literal

from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse
from pydantic import Field

from backend.api.reasoning import Project
from backend.api.resolution import Decision
from backend.resolver.capture import StaleFinding
from backend.resolver.patches import PatchError
from backend.validator.service import validate
from backend.validator.static_checks import ValidationError

router = APIRouter(prefix="/api/validation/project/{project_id}", tags=["Validation Center"])


class Review(Decision):
    decision: Literal["approved"]
    criteria: str = Field(default="", max_length=3072)
    run_tests: bool = False


@router.post("/check")
def check(project_id: Project, review: Review):
    if not review.confirmed:
        raise HTTPException(422, "Confirm the review before validation.")
    try:
        return JSONResponse(validate(project_id, review), headers={"Cache-Control": "no-store"})
    except StaleFinding as exc:
        raise HTTPException(409, "The workspace or candidate changed. Prepare a new review.") from exc
    except (ValidationError, PatchError) as exc:
        raise HTTPException(422, str(exc)) from exc
    except (ValueError, LookupError, OSError, sqlite3.Error, RecursionError, subprocess.SubprocessError) as exc:
        raise HTTPException(409, "Could not verify the Python snapshot.") from exc
