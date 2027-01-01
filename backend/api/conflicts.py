"""Read-only Conflict Center. Never accept caller-supplied reports or paths."""

import sqlite3
from typing import Annotated

from fastapi import APIRouter, HTTPException, Path
from fastapi.responses import JSONResponse

from backend.ast_engine.analysis import AnalysisLimit
from backend.change_detector.structural_service import structural_report
from backend.conflict_detector.engine import detect
from backend.resolver.context import digest

router = APIRouter(prefix="/api/conflicts", tags=["Conflicts"])


@router.get("/project/{project_id}")
def project_conflicts(project_id: Annotated[int, Path(ge=1, le=2**63 - 1)]):
    try:
        result = detect(structural_report(project_id))
    except AnalysisLimit as exc:
        raise HTTPException(422, "Analysis limit reached. No verdict available.") from exc
    except LookupError as exc:
        raise HTTPException(404, "Project baseline unavailable.") from exc
    except (OSError, sqlite3.Error, ValueError) as exc:
        raise HTTPException(409, "Cannot verify both workspaces against the baseline.") from exc
    return JSONResponse(result, headers={"Cache-Control": "no-store",
                                         "X-Conflict-Snapshot": digest(result)})
