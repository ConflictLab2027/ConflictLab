"""Read-only local analytics for the archived pilot."""
from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse, Response

from backend.benchmark import reports

router = APIRouter(prefix="/api/analytics", tags=["Research Analytics"])
HEADERS = {"Cache-Control":"no-store", "X-Content-Type-Options":"nosniff"}


def guarded(fn):
    try:
        return fn()
    except (OSError, RuntimeError, ValueError, KeyError, TypeError) as exc:
        raise HTTPException(409, "Analytics evidence unavailable or changed. Verify frozen pilot files.") from exc


@router.get("/pilot")
def pilot():
    return JSONResponse(guarded(lambda: reports.pilot()[0]), headers=HEADERS)


@router.get("/download")
def download():
    return Response(guarded(reports.archive), media_type="application/zip",
                    headers={**HEADERS,"Content-Disposition":'attachment; filename="conflictlab-m14.zip"'})


@router.get("/tables")
def tables():
    return Response(guarded(lambda: reports.printable(reports.pilot()[0])), media_type="text/html",
                    headers={**HEADERS, "Content-Security-Policy":"default-src 'none'; style-src 'unsafe-inline'"})
