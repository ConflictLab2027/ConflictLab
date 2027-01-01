"""Experiment Lab accepts only identifiers from the fixed local corpus."""
from threading import Lock

import httpx
from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse

from backend.benchmark.runner import Batch, corpus, run
from backend.slm.service import generation_lock

router = APIRouter(prefix="/api/benchmark", tags=["Experiment Lab"])
busy = Lock()


@router.get("/cases")
def catalog():
    try:
        cases, fixtures, freeze = corpus()
    except (OSError, RuntimeError) as exc:
        raise HTTPException(409, "Unable to verify benchmark files.") from exc
    return dict(version=freeze["version"], cases=[
        dict(id=k, family=fixtures[k]["family"], task_a=v["task_a"], task_b=v["task_b"])
        for k, v in cases.items()])


@router.post("/run")
def experiment(batch: Batch):
    if batch.paired and len(batch.ids) != 1:
        raise HTTPException(422, "Choose one case for paired inference. Use the CLI for larger batches.")
    if not busy.acquire(blocking=False):
        raise HTTPException(409, "An experiment is already running.")
    held = False
    try:
        if batch.paired:
            held = generation_lock.acquire(blocking=False)
            if not held:
                raise HTTPException(409, "Model is busy.")
        artifact = run(batch)
        return JSONResponse(artifact, headers={"Cache-Control": "no-store"})
    except ValueError as exc:
        raise HTTPException(422, "Invalid benchmark request or response.") from exc
    except (OSError, RuntimeError, KeyError, httpx.HTTPError) as exc:
        raise HTTPException(503, "Check the frozen files and any requested local model.") from exc
    finally:
        if held:
            generation_lock.release()
        busy.release()
