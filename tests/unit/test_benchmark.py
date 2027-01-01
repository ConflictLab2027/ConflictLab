"""Offline benchmark and label integrity tests. No model or application startup."""
from collections import Counter
import json
import subprocess

import pytest

from backend.benchmark import runner, methods
from research.ground_truth.freeze import compare, calculate
from research.benchmarks.build import cases


def test_frozen_corpus():
    public, fixtures, frozen = runner.corpus()
    frozen.pop("frozen_at")
    assert frozen == calculate()
    assert frozen["human_sign_off"] == frozen["human_verification"] == "pending"
    assert frozen["review"]["agreements"] == 60 and frozen["review"]["cohens_kappa"] == 1
    assert Counter(f["family"] for f in fixtures.values()) == dict.fromkeys(
        ("independent", "dependency", "same_function", "delete_modify", "signature", "multi_file_class"), 10)
    assert len(public) == 60
    for case, fixture, label in cases():
        key = case["id"]
        assert case == public[key] and fixture == fixtures[key] and label["label"] == frozen["labels"][key]
        assert set(case) == {"base", "agent_a", "agent_b", "task_a", "task_b", "id"}
        for files in (case["base"], case["agent_a"], case["agent_b"], fixture["reference"]):
            assert files.keys() == case["base"].keys()
            for path, text in files.items():
                compile(text, path, "exec")
        assert case["base"] != case["agent_a"] != case["agent_b"] != case["base"]


def test_disagreement_and_undefined_kappa():
    a = dict(id="1", label="conflict", reason="overlap", flag="no", confidence="high")
    b = dict(a, id="2", label="compatible")
    assert compare([a], [a])["cohens_kappa"] is None
    result = compare([a, b], [a, dict(b, label="conflict")])
    assert result["agreement_percent"] == 50 and result["cohens_kappa"] == 0
    queued, = result["human_adjudication"]
    assert queued["original"] == b and queued["human_decision"] is None
    assert compare([a], [dict(a, flag="yes")])["human_adjudication"]
    for bad in [[a, a], [b], [dict(a, confidence=None)], [dict(a, reason="")]]:
        with pytest.raises(ValueError):
            compare([a], bad)


def test_bad_freeze(monkeypatch):
    monkeypatch.setattr(runner, "FREEZE", "0"*64)
    with pytest.raises(RuntimeError, match="integrity"):
        runner.corpus()


def test_failed_git_is_not_a_prediction(monkeypatch):
    case = runner.corpus()[0]["6d309fd33585"]
    monkeypatch.setattr(methods, "git", lambda *a, **kw: subprocess.CompletedProcess(a, 128, b"", b"error"))
    result = runner.measure(methods.textual, case)
    assert result["prediction"] is None and "error" in result


def test_static_outputs_only():
    ref = {"x.py": "raise RuntimeError()"}
    def check(text, done=True):
        return methods.inspect_candidate(dict(response=text, done=done, done_reason="stop"), ref)
    assert check(json.dumps(ref)) == "same_ast"
    assert check('{"x.py":"pass"}') == "different_ast"
    assert check('{"x.py":"pass"}', False) == "incomplete"
    assert check('{"x.py":"return 1"}') == "invalid_output"
    assert check('{"x.py":"pass","x.py":"pass"}') == "invalid_output"
    assert check('{"../x.py":"pass"}') == "invalid_paths"


def test_paired_mock_and_blinding(monkeypatch):
    monkeypatch.setattr(runner, "environment", lambda paired: {})
    attempts = []
    def fake(client, **args):
        assert client.base_url == runner.LOCAL
        attempts.append(args)
        if len(attempts) == 1:
            raise runner.SLMError("offline")
        return dict(response='{"core.py":"pass"}', done=True, done_reason="stop")
    monkeypatch.setattr(runner.OllamaClient, "generate", fake)
    key = "6d309fd33585"
    report = runner.run(runner.Batch(ids=[key]))
    assert not attempts
    report = runner.run(runner.Batch(ids=[key], paired=True))
    assert [r["seed"] for r in attempts] == [42, 42, 43, 43]
    assert [s["status"] for r in report["trials"] for s in r["resolution"]] == [
        "error", "different_ast", "different_ast", "different_ast"]
    assert [("AST analysis" in a["prompt"]) for a in attempts] == [False, True, True, False]
    for a in attempts:
        prompt = a["prompt"]
        assert prompt.startswith(attempts[0]["prompt"])
        assert all(token not in prompt for token in (key, "reference", "acceptance", "label", "same_function",
                                                     "(x + 4) * 2"))


def test_optional_seed_transport(monkeypatch):
    requests = []
    def post(self, path, json):
        requests.append(json)
        return runner.httpx.Response(200, json={"done": True}, request=runner.httpx.Request("POST", path))
    monkeypatch.setattr(runner.httpx.Client, "post", post)
    client = runner.OllamaClient()
    client.generate("p", **methods.OPTIONS)
    client.generate("p", seed=0, **methods.OPTIONS)
    assert "seed" not in requests[0]["options"] and requests[1]["options"]["seed"] == 0
