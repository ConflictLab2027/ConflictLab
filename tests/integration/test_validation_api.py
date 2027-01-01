"""Private Git, SQLite and API workflow. Never invoke a real Docker engine."""
import json
import os

import pytest

import test_resolution_api as studio
from backend.resolver.context import digest

API = "/api/validation/project/1/check"


@pytest.fixture
def lab_source():
    return {"sample.py": b"value = 1\n",
            "test_sample.py": b"from sample import value\n\ndef test_value():\n    assert value == 27\n"}


def approved(lab):
    studio.edits(lab)
    info, key = studio.preview(lab)
    request = dict(key, patch=studio.patch("value = 27\n"))
    candidate = lab.client.post(studio.API + "manual", json=request).json()
    request.update(candidate_id=candidate["candidate_id"], decision="approved")
    assert lab.client.post(studio.API + "decision", json=request).status_code == 200
    return request


def test_review_static_and_blocked(lab):
    key = approved(lab)
    response = lab.client.post(API, json=dict(key, criteria="sample.py::value == 27"))
    assert response.status_code == 200, response.text
    result = response.json()
    assert result.pop("report_hash") == digest(result)
    assert result["status"] == "blocked" and not result["merge_eligible"]
    assert result["static_passed"] and not result["runtime"]["results"]
    assert result["versions"]["baseline"]["tests"] == ["test_sample.py::test_value"]
    assert result["checks"][0]["states"] == {"baseline":"mismatch", "agent_a":"mismatch",
                                            "agent_b":"match", "candidate":"match"}
    assert lab.client.post(API, json=dict(key, run_tests=True)).status_code == 422
    for change in ({"decision":"rejected"}, {"confirmed":False}, {"criteria":"bad.py::foo"},
                   {"command":"bad"}, {"run_tests":1}, {"merge_eligible":True}):
        assert lab.client.post(API, json=dict(key, **change)).status_code == 422
    result = lab.client.post(API, json=dict(key, criteria="sample.py::value == 1")).json()
    assert result["status"] == "failed" and result["checks"][0]["regression"]
    assert "mismatch" in result["feedback"] and not result["merge_eligible"]
    for root, expected in ((lab.source,1),(lab.path_a,12),(lab.path_b,27)):
        assert (root/"sample.py").read_bytes() == f"value = {expected}\n".encode()


def test_review_stale_or_forged(lab):
    key = approved(lab)
    for change in ({"patch":studio.patch("value = 9")},{"candidate_id":"f"*64},
                   {"plan_hash":"a"*64},{"snapshot":"4"*64}):
        assert lab.client.post(API, json=dict(key, **change)).status_code == 409
    (lab.path_b/"test_sample.py").write_text("def test_x(): pass")
    assert lab.client.post(API, json=key).status_code == 409
    result = lab.client.post(API, json=approved(lab)).json()
    assert not result["static_passed"]
    assert "test suite changed" in result["feedback"]


def test_simulated_runtime(lab, monkeypatch):
    from backend.validator import docker_runner
    key = dict(approved(lab), run_tests=True)
    monkeypatch.setattr(docker_runner, "available", lambda: True)
    def fake(files, timeout):
        assert set(files) == {"sample.py", "test_sample.py"}
        value = files["sample.py"].strip().split()[-1]
        success = value != "27"
        return {"exit":0 if success else 1, "tests":{"test_value":"passed" if success else "failed"},
                "status":"passed" if success else "failed"}
    monkeypatch.setattr(docker_runner, "_run_one", fake)
    data = lab.client.post(API, json=key).json()
    assert data["status"] == "failed" and not data["merge_eligible"]
    assert data["runtime"]["regressions"]["candidate"] == ["test_value"]
    assert "test_value" in data["feedback"]
    assert lab.client.post(API, json=dict(key, criteria="sample.py::value == 2")).status_code == 422


@pytest.mark.skipif(os.getenv("CONFLICTLAB_BROWSER_TEST") != "1", reason="opt-in Edge")
def test_validation_browser(lab):
    from browser_runner import run_browser
    studio.edits(lab)
    run_browser("validation_browser.cjs", "fixture")
    for root, expected in ((lab.source,1),(lab.path_a,12),(lab.path_b,27)):
        assert (root/"sample.py").read_bytes() == f"value = {expected}\n".encode()


def test_required_test_and_stale_run(lab, monkeypatch):
    from backend.validator import docker_runner
    key = approved(lab)
    invalid = dict(key, criteria="pytest test_sample.py::test_absent")
    assert lab.client.post(API, json=invalid).status_code == 422
    request = dict(key, run_tests=True, criteria="pytest test_sample.py::test_value")
    monkeypatch.setattr(docker_runner, "available", lambda: True)

    def run(sources, timeout):
        return {name: {"status":"passed", "exit":0, "tests":{"other":"passed"}}
                for name in sources}

    monkeypatch.setattr(docker_runner, "run", run)
    result = lab.client.post(API, json=request).json()
    assert result["checks"][0]["states"]["candidate"] == "missing"
    assert result["status"] == "failed" and not result["merge_eligible"]

    def changed(sources, timeout):
        (lab.path_b/"sample.py").write_bytes(b"value = 31\n")
        return run(sources, timeout)

    monkeypatch.setattr(docker_runner, "run", changed)
    assert lab.client.post(API, json=request).status_code == 409
