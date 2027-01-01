"""Deterministic proposals are explicitly separated from real Ollama runs."""

import os
import time
from concurrent.futures import ThreadPoolExecutor

import pytest


def identity(workspace):
    return {"workspace_id": workspace["id"], "agent_name": workspace["agent_name"]}


def fixture_task(workspace, edits=None):
    from backend.agents.context_builder import collect_context
    from backend.agents.task_database import create_task
    from backend.agents.task_lifecycle import transition_task
    from backend.agents.result_database import save_generation_result

    info = identity(workspace)
    instruction = "Update sample.py and add extra.py"
    task = create_task(**info, instruction=instruction)["id"]
    for state in ("preparing", "generating", "validating"):
        transition_task(task, state)
    save_generation_result(task, {
        **info, "model": "fixture", "prompt": instruction, "metrics": {}, "budget": {},
        "effective_context": collect_context(**info, instruction=instruction),
        "response": {"summary": "fixture", "edits": edits if edits is not None else [
            {"operation": "modify", "path": "sample.py", "content": "value = 7\n"},
            {"operation": "create", "path": "extra.py", "content": "extra = 3\n"},
        ]},
        "edits_applied": False, "code_executed": False,
    })
    return "/api/agents/tasks/" + task


def apply(lab, url, workspace, **extra):
    return lab.client.post(url + "/apply", json={**identity(workspace), "confirmed": True, **extra})


def test_authorization_and_single_application(lab):
    url = fixture_task(lab.a)
    assert apply(lab, url, lab.b).status_code == 403
    assert apply(lab, url, lab.a, confirmed=False).status_code == 409
    assert apply(lab, url, lab.a, confirmed=1).status_code == 422
    assert apply(lab, url, lab.a, edits=[]).status_code == 422
    assert lab.client.post(url + "/apply", json=identity(lab.a)).status_code == 422
    assert not (lab.path_a / "extra.py").exists()
    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(lambda _: apply(lab, url, lab.a), range(2)))
    assert sorted(r.status_code for r in results) == [200, 409]
    outcome = next(r.json() for r in results if r.status_code == 200)
    assert outcome["edits_applied"] and outcome["recovery_cleanup_complete"]
    assert not outcome["code_executed"] and not outcome["commit_created"]
    assert (lab.path_a / "sample.py").read_bytes() == b"value = 7\n"
    assert (lab.path_a / "extra.py").read_bytes() == b"extra = 3\n"
    assert not (lab.path_b / "extra.py").exists()
    record = lab.client.get(url + "/result", params=identity(lab.a)).json()
    assert record["edits_applied"] and record["application"]["status"] == "applied"
    assert "recovery_path" not in record["application"]


def test_stale_source_conflict(lab):
    url = fixture_task(lab.a)
    (lab.path_a / "sample.py").write_bytes(b"local = 4\n")
    assert apply(lab, url, lab.a).status_code == 409
    assert (lab.path_a / "sample.py").read_bytes() == b"local = 4\n"
    assert not (lab.path_a / "extra.py").exists()


def test_second_file_failure_rolls_back(lab, monkeypatch):
    from backend.agents import edit_mutation
    url = fixture_task(lab.b)
    real = edit_mutation.apply_single_edit

    def fail_second(root, edit):
        if edit["path"] == "extra.py":
            raise OSError("injected failure")
        return real(root, edit)

    monkeypatch.setattr(edit_mutation, "apply_single_edit", fail_second)
    assert apply(lab, url, lab.b).status_code == 409
    record = lab.client.get(url + "/result", params=identity(lab.b)).json()
    assert record["application"]["status"] == "rolled_back"
    assert (lab.path_b / "sample.py").read_bytes() == b"value = 1\n"
    assert not (lab.path_b / "extra.py").exists()
    assert not list(lab.path_b.parent.glob("conflictlab_apply_*"))


def test_replaced_backup_is_preserved_and_blocks(lab, monkeypatch):
    from backend.agents import application_service as service
    url = fixture_task(lab.a)
    real = service.apply_prepared_edits

    def replace_storage(prepared):
        result = real(prepared)
        path = prepared["recovery_path"]
        path.rename(path.with_name("retained"))
        path.mkdir()
        (path / "sentinel").touch()
        return result

    monkeypatch.setattr(service, "apply_prepared_edits", replace_storage)
    result = apply(lab, url, lab.a)
    assert result.status_code == 409 and "Manual recovery" in result.text
    assert list(lab.path_a.parent.glob("conflictlab_apply_*/sentinel"))
    assert (lab.path_a.parent / "retained/backup/0").read_bytes() == b"value = 1\n"
    assert apply(lab, fixture_task(lab.b), lab.b).status_code == 409


@pytest.mark.skipif(os.getenv("CONFLICTLAB_LIVE_TEST") != "1", reason="opt-in local inference")
@pytest.mark.parametrize("lab", [True], indirect=True)
def test_live_ollama_both_agents(lab, monkeypatch):
    from backend.config import settings
    from backend.services.baseline_service import verify_baseline
    monkeypatch.setattr(settings, "ollama_url", "http://127.0.0.1:11434")
    monkeypatch.setattr(settings, "model_name", "qwen2.5-coder:3b")
    queued = []
    for workspace, directory, value in [(lab.a, lab.path_a, 12), (lab.b, lab.path_b, 27)]:
        instruction = (f"Modify only sample.py. Replace its single assignment with value = {value}. "
                       "Return exactly one modify edit with that line and no other code.")
        reply = lab.client.post("/api/agents/tasks", json={**identity(workspace),
                                                           "instruction": instruction})
        assert reply.status_code == 202, reply.text
        queued.append((workspace, directory, value, "/api/agents/tasks/" + reply.json()["task"]["id"]))
    for workspace, directory, value, url in queued:
        params = identity(workspace)
        deadline = time.monotonic() + 180
        while time.monotonic() < deadline:
            task = lab.client.get(url, params=params).json()["task"]
            if task["status"] in {"completed", "cancelled", "failed"}:
                break
            time.sleep(0.25)
        assert task["status"] == "completed", task.get("error_message")
        result = lab.client.get(url + "/result", params=params).json()
        assert result["model"] == "qwen2.5-coder:3b" and result["metrics"]["output_tokens"] > 0
        print(workspace["agent_name"], result["model"], result["metrics"])
        edit, = result["response"]["edits"]
        assert edit["operation"] == "modify" and edit["path"] == "sample.py"
        assert edit["content"].strip() == f"value = {value}"
        assert (directory / "sample.py").read_bytes() == b"value = 1\n"
        response = apply(lab, url, workspace)
        assert response.status_code == 200, response.text
        assert not response.json()["code_executed"]
    assert (lab.path_a / "sample.py").read_text().strip() == "value = 12"
    assert (lab.path_b / "sample.py").read_text().strip() == "value = 27"
    assert verify_baseline(lab.source, lab.baseline)["integrity_valid"]


def test_interruption_during_staging_blocks_mutation(lab, monkeypatch):
    from backend.agents import application_service as service
    real = service.begin_application
    retained = lab.path_b.parent / "conflictlab_reset_retained"

    def competing_registration(*args):
        record = real(*args)
        retained.mkdir()
        return record

    url = fixture_task(lab.a)
    monkeypatch.setattr(service, "begin_application", competing_registration)
    assert apply(lab, url, lab.a).status_code == 409
    assert retained.is_dir()
    assert not (lab.path_a / "extra.py").exists()
    assert (lab.path_a / "sample.py").read_bytes() == b"value = 1\n"
    assert lab.client.get(url + "/result", params=identity(lab.a)).json()[
        "application"]["status"] == "rolled_back"


def test_lost_application_acknowledgement_and_change_apis(lab, monkeypatch):
    from backend.agents import application_service as service
    real = service.finish_application

    def lose_ack(*args):
        real(*args)
        raise OSError("lost acknowledgement")

    monkeypatch.setattr(service, "finish_application", lose_ack)
    url = fixture_task(lab.a)
    assert apply(lab, url, lab.a).status_code == 200
    assert apply(lab, url, lab.a).status_code == 409
    changes = "/api/changes/project/1"
    for name, count in [("agent_a", 2), ("agent_b", 0)]:
        result = lab.client.get(changes + "/all", params={"agent": name})
        assert result.status_code == 200, result.text
        assert result.json()["total_changes"] == count
    diff = lab.client.get(changes + "/diff", params={"path": "sample.py"})
    assert diff.status_code == 200, diff.text
    assert diff.json()["original_text"].strip() == "value = 1"
    assert diff.json()["current_text"].strip() == "value = 7"
    baseline = lab.client.get("/api/repositories/project/1/baseline/verify")
    assert baseline.json()["integrity_valid"]
    assert not list(lab.path_a.parent.glob("conflictlab_apply_*"))


def test_delete_only_in_approving_workspace_and_reset(lab):
    url = fixture_task(lab.b, edits=[
        {"operation": "delete", "path": "sample.py", "content": ""}
    ])
    assert apply(lab, url, lab.a).status_code == 403
    response = apply(lab, url, lab.b)
    assert response.status_code == 200, response.text
    assert response.json()["operation_counts"]["delete"] == 1
    assert not (lab.path_b / "sample.py").exists()
    for directory in (lab.source, lab.path_a):
        assert (directory / "sample.py").read_bytes() == b"value = 1\n"
    result = lab.client.post("/api/workspaces/project/1/reset?agent=agent_b",
                             json={"confirmed": True})
    assert result.status_code == 200, result.text
    assert (lab.path_b / "sample.py").read_bytes() == b"value = 1\n"


@pytest.mark.skipif(os.getenv("CONFLICTLAB_LIVE_TEST") != "1", reason="opt-in local inference")
@pytest.mark.parametrize("lab", [True], indirect=True)
def test_live_independent_function_changes(lab, monkeypatch):
    """Review both proposals structurally before applying. Never import the output."""
    import ast
    from backend.config import settings
    from backend.database import get_connection

    monkeypatch.setattr(settings, "ollama_url", "http://127.0.0.1:11434")
    monkeypatch.setattr(settings, "model_name", "qwen2.5-coder:3b")
    cases = [(lab.a, lab.path_a, "increment", "+"), (lab.b, lab.path_b, "decrement", "-")]
    proposals = []
    for workspace, directory, name, op in cases:
        instruction = (f"Modify only sample.py. Preserve the module assignment value = 1. "
                       f"Append one Python function named {name} with parameter n. "
                       f"Its only statement must return n {op} value. Do not add calls, "
                       "imports, examples, docstrings or annotations. Return one modify edit.")
        response = lab.client.post("/api/agents/tasks",
                                   json={**identity(workspace), "instruction": instruction})
        assert response.status_code == 202
        task_id = response.json()["task"]["id"]
        proposals.append((workspace, directory, name, op, "/api/agents/tasks/" + task_id))

    for workspace, directory, name, op, url in proposals:
        deadline = time.monotonic() + 180
        while time.monotonic() < deadline:
            task = lab.client.get(url, params=identity(workspace)).json()["task"]
            if task["status"] in {"completed", "failed", "cancelled"}:
                break
            time.sleep(.25)
        assert task["status"] == "completed", task.get("error_message")
        result = lab.client.get(url + "/result", params=identity(workspace)).json()
        assert result["model"] == "qwen2.5-coder:3b"
        assert result["metrics"]["output_tokens"] > 0
        assert name in result["prompt"]
        assert result["effective_context"]["selected_files"][0]["content"] == "value = 1\n"
        edit, = result["response"]["edits"]
        assert (edit["operation"], edit["path"]) == ("modify", "sample.py")
        expected = f"value = 1\ndef {name}(n):\n    return n {op} value\n"
        assert ast.dump(ast.parse(edit["content"])) == ast.dump(ast.parse(expected))
        assert apply(lab, url, workspace).status_code == 200
        assert (directory / "sample.py").read_bytes() == edit["content"].encode("utf-8")
        print(name, result["metrics"])

    assert b"decrement" not in (lab.path_a / "sample.py").read_bytes()
    assert b"increment" not in (lab.path_b / "sample.py").read_bytes()
    assert lab.client.get("/api/repositories/project/1/baseline/verify").json()["integrity_valid"]
    with get_connection() as con:
        assert con.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert not con.execute("PRAGMA foreign_key_check").fetchall()
