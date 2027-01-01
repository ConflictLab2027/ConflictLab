"""Local reports for registered workspaces and deterministic teaching examples."""
import subprocess
from typing import Literal

from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse

from backend.benchmark import methods, runner
from backend.resolver.context import digest

router = APIRouter(prefix="/api/reports", tags=["Reports"])

EXAMPLES = {"dependency":"c0e03e14de96", "overlap":"6d309fd33585", "independent":"125cd8e7eba3"}


@router.get("/demo/{example}")
def demonstration(example: Literal["dependency","overlap","independent"]):
    try:
        cases, _, _ = runner.corpus()
        case = cases[EXAMPLES[example]]
        report = dict(schema="conflictlab.demo.v1", case=case, git=methods.textual(case),
                      ast=methods.structural(case), freeze_sha256=runner.FREEZE,
                      inference=False, executed=False, workspace_modified=False)
    except (OSError, ValueError, KeyError, RuntimeError, subprocess.SubprocessError) as exc:
        raise HTTPException(409, "Verify the frozen examples and local Git installation.") from exc
    return JSONResponse(report, headers={"Cache-Control":"no-store", "X-Conflict-Snapshot":digest(report)})
