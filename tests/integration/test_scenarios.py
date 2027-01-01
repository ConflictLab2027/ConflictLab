"""Replay fixed examples through the production endpoints with real isolated Git."""

import hashlib
import json

import pytest

from test_application_api import apply, fixture_task


@pytest.fixture
def lab_source():
    return {"pricing.py": b"def price(units):\n    return units * 10\n",
            "limits.py": b"minimum = 1\nmaximum = 100\n"}


def snapshot(root):
    return {p.name: p.read_bytes().decode() for p in root.iterdir() if p.name != ".git"}


@pytest.mark.parametrize("key, paths_a, paths_b", [
    ("separate-files", ["pricing.py"], ["limits.py"]),
    ("separate-lines", ["limits.py"], ["limits.py"]),
    ("same-line", ["pricing.py"], ["pricing.py"]),
    ("delete-modify", ["limits.py"], ["limits.py"]),
    ("multi-file", ["rates.py", "pricing.py"], ["rates.py", "pricing.py"]),
])
def test_repeatable_scenario_and_registered_equivalent(lab, key, paths_a, paths_b):
    from backend.database import get_connection
    from backend.services.agent_commit_service import git_text
    url = "/api/agents/scenarios/run"
    report = lab.client.post(url, json={"scenario": key}).json()
    assert report == lab.client.post(url, json={"scenario": key}).json()
    fingerprint = report.pop("report_sha256")
    data = json.dumps(report, sort_keys=True, separators=(",", ":")).encode()
    assert fingerprint == hashlib.sha256(data).hexdigest()
    assert report["mode"] == "fixture"
    assert not any(report[k] for k in (
        "inference_used", "code_executed", "registered_workspace_modified"))
    assert report["baseline"] == snapshot(lab.source) == snapshot(lab.path_a) == snapshot(lab.path_b)
    with get_connection() as db:
        assert db.execute("SELECT count(*) FROM agent_tasks").fetchone()[0] == 0
        assert db.execute("SELECT count(*) FROM agent_edit_applications").fetchone()[0] == 0

    for workspace, root, paths in [(lab.a, lab.path_a, paths_a), (lab.b, lab.path_b, paths_b)]:
        expected = report["agents"][workspace["agent_name"]]
        assert [e["path"] for e in expected["edits"]] == paths
        task = fixture_task(workspace, edits=expected["edits"])
        outcome = apply(lab, task, workspace)
        assert outcome.status_code == 200, outcome.text
        assert outcome.json()["recovery_cleanup_complete"]
        assert snapshot(root) == expected["files"]
        assert git_text(root, "rev-parse", "HEAD") == lab.baseline["commit_id"]
        changes = lab.client.get("/api/changes/project/1/all",
                                 params={"agent": workspace["agent_name"]}).json()
        assert changes["total_changes"] == len(paths)
        if workspace == lab.a:
            assert snapshot(lab.path_b) == report["baseline"]

    assert snapshot(lab.path_a) == report["agents"]["agent_a"]["files"]
    assert snapshot(lab.path_a) != snapshot(lab.path_b)
    assert lab.client.get("/api/repositories/project/1/baseline/verify").json()["integrity_valid"]
    with get_connection() as db:
        assert db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert not db.execute("PRAGMA foreign_key_check").fetchall()


def test_scenario_rejects_caller_supplied_paths_and_edits(lab):
    url = "/api/agents/scenarios/run"
    for injected in ({"path": "sample.py"}, {"edits": []}, {"workspace_id": lab.a["id"]}):
        assert lab.client.post(url, json={"scenario": "same-line", **injected}).status_code == 422
    assert lab.client.post(url, json={"scenario": "../outside"}).status_code == 404
    assert snapshot(lab.path_a) == snapshot(lab.path_b) == snapshot(lab.source)
