"""M10 on a private real Git/SQLite lab. No candidate is imported or executed."""

import json
import os

import pytest

API = "/api/resolution/project/1/"


def edits(lab):
    (lab.path_a / "sample.py").write_bytes(b"value = 12\n")
    (lab.path_b / "sample.py").write_bytes(b"value = 27\n")


def preview(lab, feedback=""):
    report = lab.client.get("/api/conflicts/project/1")
    key = {"snapshot": report.headers["X-Conflict-Snapshot"], "feedback": feedback}
    response = lab.client.post(API + "preview", json=key)
    assert response.status_code == 200, response.text
    info = response.json()
    return info, dict(key, plan_hash=info["plan_hash"], confirmed=True)


def patch(code):
    return json.dumps({"explanation": "Use reviewed value", "patches": [{"id": "S1", "code": code}]})


def test_manual_review_and_stale_decisions(lab):
    edits(lab)
    (lab.path_b / "extra.py").write_bytes(b"other = 3\n")
    info, key = preview(lab)
    assert info["findings"][0]["rule"] == "C08"
    assert info["paths"] == ["extra.py", "sample.py"]
    assert info["regions"][0]["agent_a"] == "value = 12\n"
    for invalid in (dict(key, confirmed=1), dict(key, confirmed=False), dict(key, path="unsafe")):
        assert lab.client.post(API + "generate", json=invalid).status_code == 422
    request = dict(key, patch=patch("value = 18\n"))
    result = lab.client.post(API + "manual", json=request)
    assert result.status_code == 200, result.text
    item = result.json()
    assert item["files"][0]["resolved"] == "other = 3\n"
    assert item["files"][1]["resolved"] == "value = 18\n"
    decision = dict(request, candidate_id=item["candidate_id"], decision="approved")
    assert lab.client.post(API + "decision", json=decision).json()["merged"] is False
    assert lab.client.post(API + "decision", json=dict(decision, candidate_id="0"*64)).status_code == 409
    (lab.path_a / "sample.py").write_bytes(b"value = 12  # stale\n")
    assert lab.client.post(API + "decision", json=decision).status_code == 409
    assert (lab.path_b / "sample.py").read_bytes() == b"value = 27\n"
    assert (lab.source / "sample.py").read_bytes() == b"value = 1\n"


def test_bounded_retries_feedback_alternatives(lab, monkeypatch):
    from backend.resolver import resolution
    edits(lab)
    monkeypatch.setattr(resolution.settings, "ollama_url", "http://127.0.0.1:11434")
    monkeypatch.setattr(resolution.settings, "max_resolution_attempts", 3)
    info, key = preview(lab, "test_value expected an integer")
    assert "test_value expected an integer" in info["prompt"]
    replies = iter(["{}", patch("value = 12"), patch("value = 27")])

    def reply(client, prompt, *args, **kwargs):
        assert kwargs["retry_limit"] == 0
        assert len(prompt.encode()) <= info["budget"]
        return {"done": True, "response": next(replies)}

    monkeypatch.setattr(resolution.OllamaClient, "generate", reply)
    result = lab.client.post(API + "generate", json=dict(key, count=2)).json()
    assert [r["status"] for r in result["attempts"]] == ["unresolved", "candidate", "candidate"]
    assert len({c["candidate_id"] for c in result["candidates"]}) == 2
    assert "distinct alternative" in result["attempts"][2]["prompt"]
    monkeypatch.setattr(resolution.OllamaClient, "generate", lambda *a, **kw: {"done": False})
    failed = lab.client.post(API + "generate", json=key).json()
    assert len(failed["attempts"]) == 3 and failed["status"] == "unresolved"
    assert not failed["candidates"]
    monkeypatch.setattr(resolution.settings, "ollama_url", "https://example.invalid")
    assert lab.client.post(API + "generate", json=key).status_code == 422


def test_cross_file_and_formatting_preservation(lab):
    (lab.path_a / "sample.py").write_bytes(b"# removed\n")
    (lab.path_b / "caller.py").write_bytes(b"from sample import value\n")
    (lab.path_b / "sample.py").write_bytes(b"value=1 # retained\n")
    info, key = preview(lab)
    assert "C06" in info["prompt"]
    assert {s["path"] for s in info["regions"]} == {"caller.py", "sample.py"}
    manual = {"explanation": "Restore compatible assignment", "patches": [
        {"id": r["id"], "code": r["agent_b"]} for r in info["regions"]]}
    result = lab.client.post(API + "manual", json=dict(key, patch=json.dumps(manual))).json()
    assert [f["resolved"] for f in result["files"]] == ["from sample import value\n", "value=1 # retained\n"]
    (lab.path_b / "bad.py").write_bytes(b"def bad(:")
    assert lab.client.post(API + "generate", json=key).status_code == 409


@pytest.mark.skipif(os.getenv("CONFLICTLAB_LIVE_TEST") != "1", reason="opt-in local model")
def test_live_resolution(lab, monkeypatch):
    from backend.config import settings
    monkeypatch.setattr(settings, "ollama_url", "http://127.0.0.1:11434")
    monkeypatch.setattr(settings, "model_name", "qwen2.5-coder:3b")
    edits(lab)
    info, key = preview(lab, "test_value failed: value must be an integer equal to 27")
    response = lab.client.post(API + "generate", json=key)
    assert response.status_code == 200, response.text
    result = response.json()
    print(result["status"], result["seconds"], [(r["status"],r.get("metrics")) for r in result["attempts"]])
    assert result["status"] == "review", result["attempts"]
    candidate, = result["candidates"]
    print(candidate["patch"])
    assert candidate["temporary_copy_verified"] and candidate["origin"] == "ollama"
    assert "value" in candidate["files"][0]["resolved"]
    assert result["attempts"][-1]["metrics"]["eval_count"] > 0
    assert (lab.source / "sample.py").read_bytes() == b"value = 1\n"
    assert (lab.path_a / "sample.py").read_bytes() == b"value = 12\n"
    assert (lab.path_b / "sample.py").read_bytes() == b"value = 27\n"


@pytest.mark.skipif(os.getenv("CONFLICTLAB_BROWSER_TEST") != "1", reason="opt-in Edge")
def test_resolution_browser(lab, monkeypatch):
    from backend.resolver import resolution
    from browser_runner import run_browser
    edits(lab)
    monkeypatch.setattr(resolution.settings, "ollama_url", "http://127.0.0.1:11434")
    replies = iter([patch("value = 12"), patch("value = 27")])
    monkeypatch.setattr(resolution.OllamaClient, "generate",
                        lambda *a, **kw: {"done": True, "response": next(replies)})
    run_browser("resolution_browser.cjs", "fixture")
    for root, expected in [(lab.source, 1), (lab.path_a, 12), (lab.path_b, 27)]:
        assert (root / "sample.py").read_bytes() == f"value = {expected}\n".encode()
