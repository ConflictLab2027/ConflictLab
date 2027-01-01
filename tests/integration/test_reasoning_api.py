"""M09 runs only in the disposable lab fixture. Live inference requires an opt-in."""

import json
import os

import pytest

API = "/api/reasoning/project/1/"
DETECT = "/api/conflicts/project/1"


@pytest.fixture
def lab_source():
    return {"sample.py": b"value = 1\n",
            "test_sample.py": b"from sample import value\n\ndef test_value():\n    assert value == 1\n"}


def applied(lab):
    from test_application_api import fixture_task, apply
    for workspace, value in ((lab.a, 12), (lab.b, 27)):
        url = fixture_task(workspace, [{"operation": "modify", "path": "sample.py",
                                        "content": f"value = {value}\n"}])
        assert apply(lab, url, workspace).status_code == 200


def selection(lab):
    response = lab.client.get(DETECT)
    return {"finding_id": response.json()["findings"][0]["id"],
            "snapshot": response.headers["X-Conflict-Snapshot"]}


def preview(lab):
    key = selection(lab)
    response = lab.client.post(API + "preview", json=key)
    assert response.status_code == 200, response.text
    data = response.json()
    return data, dict(key, confirmed=True, request_hash=data["request_hash"])


def test_provenance_budget_and_revalidation(lab, monkeypatch):
    from backend.resolver import runtime
    applied(lab)
    data, approval = preview(lab)
    assert data["finding"]["rule"] == "C08"
    assert data["tasks"]["agent_a"]["task_id"] != data["tasks"]["agent_b"]["task_id"]
    prompt = json.loads(data["prompt"].split("\n", 1)[1])
    for name, expected in [("agent_a", 12), ("agent_b", 27)]:
        assert prompt[name]["objective"] == "Update sample.py and add extra.py"
        assert prompt[name]["original"]["text"].strip() == "value = 1"
        assert prompt[name]["modified"]["text"].strip() == f"value = {expected}"
    assert prompt["tests"][0]["path"] == "test_sample.py"
    assert "assert value" in prompt["tests"][0]["excerpt"]
    assert data["budget"]["input_bytes"] <= data["budget"]["available"]
    assert preview(lab)[0] == data
    monkeypatch.setattr(runtime.OllamaClient, "generate", lambda *a: pytest.fail("unexpected call"))
    for wrong, code in [(dict(approval, confirmed=False), 422), (dict(approval, confirmed=1), 422),
                        (dict(approval, path="../sample.py"), 422),
                        (dict(approval, request_hash="0" * 64), 409)]:
        assert lab.client.post(API + "run", json=wrong).status_code == code
    (lab.path_a / "sample.py").write_bytes(b"value = 12 # same tree, changed bytes\n")
    assert lab.client.post(API + "run", json=approval).status_code == 409
    updated, _ = preview(lab)
    assert updated["tasks"]["agent_a"]["task_id"] is None
    (lab.path_b / "bad.py").write_bytes(b"if (")
    assert lab.client.post(API + "preview", json=selection_from(approval)).status_code == 409


def selection_from(approval):
    return {k: approval[k] for k in ("finding_id", "snapshot")}


def test_cross_file_and_missing_source(lab):
    (lab.path_a / "sample.py").write_bytes(b"# removed binding")
    (lab.path_b / "consumer.py").write_bytes(b"from sample import value\n")
    data, _ = preview(lab)
    context = json.loads(data["prompt"].split("\n", 1)[1])
    assert context["rule"] == "C06" and context["dependency"]["target"] == "sample.value"
    assert context["agent_a"]["modified"] is None and context["agent_b"]["original"] is None
    assert context["agent_b"]["modified"]["text"].strip() == "from sample import value"
    assert context["agent_a"]["objective"] is None


def test_local_only_and_invalid_output(lab, monkeypatch):
    from backend.config import settings
    from backend.resolver.runtime import OllamaClient, SLMError, generation_lock
    from backend.resolver.context import digest
    applied(lab)
    _, approval = preview(lab)
    monkeypatch.setattr(settings, "ollama_url", "https://example.invalid")
    assert lab.client.post(API + "run", json=approval).status_code == 422
    monkeypatch.setattr(settings, "ollama_url", "http://127.0.0.1:11434")
    with monkeypatch.context() as model_patch:
        model_patch.setattr(settings, "model_name", "example:cloud")
        _, cloud = preview(lab)
        assert lab.client.post(API + "run", json=cloud).status_code == 422
    with generation_lock:
        assert lab.client.post(API + "run", json=approval).status_code == 422
    monkeypatch.setattr(OllamaClient, "generate", lambda *a: {"done": True, "response": '{"edits":[]}'})
    trace = lab.client.post(API + "run", json=approval).json()
    assert trace["status"] == "invalid" and "assessment" not in trace["result"]
    assert trace.pop("trace_hash") == digest(trace)

    def offline(*args):
        raise SLMError("local failure")

    monkeypatch.setattr(OllamaClient, "generate", offline)
    assert lab.client.post(API + "run", json=approval).json()["status"] == "failed"
    assert (lab.path_b / "sample.py").read_bytes() == b"value = 27\n"


@pytest.mark.skipif(os.getenv("CONFLICTLAB_LIVE_TEST") != "1", reason="opt-in Ollama")
def test_live_reasoning(lab, monkeypatch):
    from backend.config import settings
    monkeypatch.setattr(settings, "ollama_url", "http://127.0.0.1:11434")
    monkeypatch.setattr(settings, "model_name", "qwen2.5-coder:3b")
    applied(lab)
    data, approval = preview(lab)
    response = lab.client.post(API + "run", json=approval)
    assert response.status_code == 200, response.text
    trace = response.json()
    print(trace["status"], trace["result"])
    assert trace["status"] == "completed" and trace["request"] == data
    assert trace["result"]["metrics"]["eval_count"] > 0
    assert set(trace["result"]["assessment"]) == {"summary", "risk", "check"}
    assert (lab.source / "sample.py").read_bytes() == b"value = 1\n"


@pytest.mark.skipif(os.getenv("CONFLICTLAB_BROWSER_TEST") != "1", reason="opt-in Edge test")
def test_browser_reasoning(lab, monkeypatch):
    from backend.config import settings
    from backend.resolver.runtime import OllamaClient
    from browser_runner import run_browser
    applied(lab)
    monkeypatch.setattr(settings, "ollama_url", "http://127.0.0.1:11434")
    calls = []

    def reply(client, prompt, *args):
        calls.append(prompt)
        return {"done": True, "response": json.dumps({"summary": "<img src=x> fixture",
                                                      "risk": "review", "check": "inspect"})}

    monkeypatch.setattr(OllamaClient, "generate", reply)
    run_browser("reasoning_browser.cjs", "fixture")
    assert len(calls) == 1
    assert (lab.source / "sample.py").read_bytes() == b"value = 1\n"
