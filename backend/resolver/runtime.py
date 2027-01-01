"""Confirmed local review. Return the complete trace to the caller without server storage."""

from datetime import datetime, timezone
from uuid import uuid4

from backend.resolver.context import ContextError, digest, parse_output
from backend.slm.client import OllamaClient, SLMError
from backend.slm.service import generation_lock


def assess(request):
    client = OllamaClient()
    if client.base_url not in {"http://127.0.0.1:11434", "http://localhost:11434",
                               "http://[::1]:11434"}:
        raise ContextError("Reasoning requires local Ollama on port 11434.")
    if "cloud" in request["model"].casefold():
        raise ContextError("Cloud model tags are disabled for private conflict evidence.")
    if not generation_lock.acquire(blocking=False):
        raise ContextError("Local model busy. Try again after the active task finishes.")
    try:
        run_id = uuid4().hex
        started = datetime.now(timezone.utc).isoformat()
        budget = request["budget"]
        result = {}
        try:
            reply = client.generate(request["prompt"], request["model"], request["temperature"],
                                    budget["window"], budget["output"])
            result["metrics"] = {key: reply.get(key) for key in (
                "prompt_eval_count", "eval_count", "attempts", "wall_time_seconds", "done_reason")}
            # Keep the hash reproducible after a browser JSON round trip (1.0 -> 1).
            for key, value in result["metrics"].items():
                if isinstance(value, float) and value.is_integer():
                    result["metrics"][key] = int(value)
            raw = reply.get("response")
            if isinstance(raw, str):
                result["raw"] = raw[:16000].encode("utf-8", "replace").decode()
                result["truncated"] = len(raw) > 16000
            if reply.get("done") is not True or reply.get("done_reason") == "length":
                raise ValueError()
            result["assessment"] = parse_output(raw)
            status = "completed"
        except SLMError:
            status = "failed"
            result["error"] = "Local inference failed. Check Ollama and the installed model."
        except (ValueError, RecursionError):
            status = "invalid"
            result["error"] = "Incomplete or invalid model output. No assessment accepted."
        trace = {"id": run_id, "project_id": request["project_id"],
                 "finding_id": request["finding"]["id"], "status": status,
                 "started_at": started, "finished_at": datetime.now(timezone.utc).isoformat(),
                 "request": request, "result": result}
        trace["trace_hash"] = digest(trace)
        return trace
    finally:
        generation_lock.release()
