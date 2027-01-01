"""M08 integration and Phase I end-to-end acceptance on disposable projects."""

import os
from pathlib import Path

import pytest


URL = "/api/conflicts/project/1"


def test_independent_identical_and_overlapping(lab):
    client = lab.client
    assert client.get(URL).json()["status"] == "clear"
    for root in (lab.path_a, lab.path_b):
        (root / "sample.py").write_bytes(b"value = 4\n")
    same = client.get(URL).json()
    assert same["identical_pairs"] == 1 and same["status"] == "clear"
    (lab.path_b / "sample.py").write_bytes(b"value = 1\nother = 8\n")
    assert client.get(URL).json()["status"] == "clear"
    (lab.path_b / "sample.py").write_bytes(b"value = 9\n")
    res = client.get(URL)
    assert res.status_code == 200 and res.headers["cache-control"] == "no-store"
    report = res.json()
    assert report["baseline_commit"] == lab.baseline["commit_id"]
    finding, = report["findings"]
    assert finding["rule"] == "C08" and finding["agent_a"]["before"]["span"]["line"] == 1
    assert finding["agent_a"]["after"]["fingerprint"] != finding["agent_b"]["after"]["fingerprint"]
    assert client.get(URL).json() == report
    assert str(lab.root) not in res.text and "value = 9" not in res.text
    assert (lab.source / "sample.py").read_bytes() == b"value = 1\n"


def test_refuse_partial_or_unsafe_scan(lab, monkeypatch):
    from backend.conflict_detector import engine
    assert lab.client.get("/api/conflicts/project/0").status_code == 422
    assert lab.client.get("/api/conflicts/project/99").status_code == 404
    (lab.path_a / "sample.py").write_bytes(b"value = 3")
    (lab.path_b / "sample.py").write_bytes(b"value = 4")
    (lab.path_b / "bad.py").write_bytes(b"def incomplete(:")
    report = lab.client.get(URL).json()
    assert report["status"] == "incomplete" and not report["findings"]
    assert report["issues"][0]["path"] == "bad.py"
    (lab.path_b / "bad.py").write_bytes(b"# now valid")
    monkeypatch.setattr(engine, "MAX_FINDINGS", 0)
    assert lab.client.get(URL).status_code == 422
    (lab.path_a / "link.py").hardlink_to(lab.path_b / "sample.py")
    result = lab.client.get(URL)
    assert result.json()["status"] == "incomplete" and "link.py" not in result.text


def import_project(lab):
    source = lab.root.parent / "phase_one"
    source.mkdir()
    (source / "sample.py").write_bytes(b"value = 1\n")
    project = lab.client.post("/api/projects", json={"name": "Phase I lab"})
    assert project.status_code == 201 and project.json()["id"] == 2
    reply = lab.client.post("/api/repositories/import/local",
                            json={"project_id": 2, "source_path": str(source)})
    assert reply.status_code == 201, reply.text
    original = Path(reply.json()["workspace_path"])
    roots = []
    for agent in ("agent-a", "agent-b"):
        response = lab.client.post("/api/workspaces/project/2/" + agent)
        assert response.status_code == 201, response.text
        roots.append(Path(response.json()["workspace_path"]))
    assert all(p.is_relative_to(lab.root) for p in [original, *roots])
    return original, roots


def test_import_and_dependency_evidence(lab):
    original, (a, b) = import_project(lab)
    (a / "sample.py").write_bytes(b"# removed\n")
    (b / "consumer.py").write_bytes(b"from sample import value\n")
    result = lab.client.get("/api/conflicts/project/2").json()
    finding, = result["findings"]
    assert finding["rule"] == "C06"
    assert finding["dependency"]["target"] == "sample.value"
    assert finding["agent_b"]["path"] == "consumer.py"
    assert (original / "sample.py").read_bytes() == b"value = 1\n"


@pytest.mark.skipif(os.getenv("CONFLICTLAB_BROWSER_TEST") != "1", reason="opt-in Edge test")
def test_conflict_center(lab):
    from browser_runner import run_browser
    for root, args, value in ((lab.path_a, "x, y", 2), (lab.path_b, "z", 3)):
        (root / "sample.py").write_text(f"value = {value}\n", encoding="utf-8")
        (root / "extra.py").write_text(f"def total({args}): pass\n", encoding="utf-8")
    run_browser("conflict_browser.cjs", "fixture")


@pytest.mark.skipif(os.getenv("CONFLICTLAB_BROWSER_TEST") != "1" or
                    os.getenv("CONFLICTLAB_LIVE_TEST") != "1", reason="opt-in Edge and local model")
def test_live_phase_one(lab, monkeypatch):
    import json
    import tempfile

    from backend.config import settings
    from backend.database import get_connection
    from browser_runner import run_browser

    monkeypatch.setattr(settings, "ollama_url", "http://127.0.0.1:11434")
    monkeypatch.setattr(settings, "model_name", "qwen2.5-coder:3b")
    monkeypatch.delenv("CONFLICTLAB_TEST_OUTPUT", raising=False)
    directory = None
    if os.getenv("CONFLICTLAB_KEEP_PHASE_ONE") == "1":
        directory = Path(tempfile.mkdtemp(prefix="conflictlab_phase1_"))
        monkeypatch.setenv("CONFLICTLAB_TEST_OUTPUT", str(directory))
    original, roots = import_project(lab)
    run_browser("conflict_browser.cjs", "live")
    assert (original / "sample.py").read_bytes() == b"value = 1\n"
    assert [(p / "sample.py").read_text().strip() for p in roots] == ["value = 12", "value = 27"]
    with get_connection() as con:
        rows = con.execute("""
            SELECT t.agent_name, t.instruction, t.status, t.started_at, t.finished_at,
                   r.model, r.metrics_json, a.status AS application
            FROM agent_tasks t JOIN agent_generation_results r ON t.id=r.task_id
            JOIN agent_edit_applications a ON a.task_id=t.id ORDER BY t.agent_name
        """).fetchall()
        assert con.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert not con.execute("PRAGMA foreign_key_check").fetchall()
    tasks = [dict(row) for row in rows]
    assert [t["agent_name"] for t in tasks] == ["agent_a", "agent_b"]
    for task in tasks:
        task["metrics"] = json.loads(task.pop("metrics_json"))
        assert task["status"] == "completed" and task["application"] == "applied"
        assert task["model"] == "qwen2.5-coder:3b" and task["metrics"]["output_tokens"] > 0
    if directory:
        (directory / "tasks.json").write_text(json.dumps(tasks, indent=2), encoding="utf-8")
        print("Phase I evidence", directory)
