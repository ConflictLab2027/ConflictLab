"""Use the real worker pool, HTTP lifecycle routes and DB with a controlled model."""

import time

import pytest
from threading import Event


@pytest.mark.parametrize("lab", [True], indirect=True)
def test_concurrent_cancellation_and_failure(lab, monkeypatch):
    from backend.agents import task_worker as worker
    from backend.agents.task_database import get_task
    from backend.agents.result_database import get_generation_result
    from backend.slm.client import SLMError
    from backend.database import get_connection

    started, release, second_ready = Event(), Event(), Event()
    calls = []
    real_context = worker.collect_context

    def context(*args):
        result = real_context(*args)
        if result["agent_name"] == "agent_b":
            second_ready.set()
        return result

    def generate(self, context):
        calls.append(context["agent_name"])
        if context["agent_name"] == "agent_a":
            started.set()
            if not release.wait(10):
                raise RuntimeError("test timeout")
            return {}
        raise SLMError("controlled failure")

    monkeypatch.setattr(worker, "collect_context", context)
    monkeypatch.setattr(worker.AgentGenerationService, "generate_edits", generate)
    base = "/api/agents/tasks"
    a = {"workspace_id": lab.a["id"], "agent_name": "agent_a"}
    b = {"workspace_id": lab.b["id"], "agent_name": "agent_b"}

    def submit(info):
        return lab.client.post(base, json={**info, "instruction": "Inspect sample.py"})

    def wait_for(task, state):
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            record = get_task(task)
            if record["status"] == state:
                return record
            time.sleep(.05)
        raise AssertionError(record["status"])

    first = submit(a).json()["task"]["id"]
    try:
        assert started.wait(5)
        assert submit(a).status_code == 409
        second = submit(b).json()["task"]["id"]
        assert second_ready.wait(5)
        assert get_task(first)["status"] == "generating"
        assert get_task(second)["status"] == "preparing"
        assert lab.client.post(f"{base}/{second}/cancel", json=a).status_code == 403
        assert lab.client.post(f"{base}/{second}/cancel", json=b).status_code == 200
        wait_for(second, "cancelled")
        assert calls == ["agent_a"]
        assert lab.client.post(f"{base}/{first}/cancel", json=a).status_code == 200
    finally:
        release.set()
    wait_for(first, "cancelled")
    assert get_generation_result(first) is None and get_generation_result(second) is None
    third = submit(b).json()["task"]["id"]
    assert "Model generation failed" in wait_for(third, "failed")["error_message"]
    assert lab.client.post(f"{base}/{third}/cancel", json=b).status_code == 409
    assert get_generation_result(third) is None
    assert (lab.path_a / "sample.py").read_bytes() == (lab.path_b / "sample.py").read_bytes()
    with get_connection() as con:
        assert con.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
