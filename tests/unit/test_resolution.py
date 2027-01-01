import json
from pathlib import Path

import pytest

from backend.resolver import patches
from backend.resolver.patches import PatchError, build_plan, stage


def fixture(original="x=1\n", left="x=2\n", right="x=3\n", path="mod.py"):
    agents, finding = {}, {}
    for agent, source in zip(patches.AGENTS, (left, right)):
        agents[agent] = {"files": [{"path": path, "baseline_source": original, "agent_source": source}]}
        finding[agent] = {"path": path, "before": {"span": None}, "after": {"span": None}}
    return {"partial": False, "agents": agents}, {"status": "review", "findings": [finding]}


def response(code, **extra):
    return json.dumps({"explanation": "review", "patches": [{"id": "S1", "code": code, **extra}]})


def test_preserve_disjoint_lines_and_files(monkeypatch):
    report, conflicts = fixture("x=1\ny=1\nz=1\n", "x=2\ny=2\nz=1\n", "x=3\ny=1\nz=3\n")
    report["agents"]["agent_b"]["files"].append(
        {"path": "pkg/extra.py", "baseline_source": None, "agent_source": "b=3\n"})
    plan = build_plan(report, conflicts)
    assert [slot["original"] for slot in plan["slots"]] == ["x=1\n"]
    written = []
    temporary = patches.TemporaryDirectory

    def temp(**kw):
        folder = temporary(**kw)
        written.append(Path(folder.name))
        return folder

    monkeypatch.setattr(patches, "TemporaryDirectory", temp)
    result = stage(plan, response("x=4"))
    assert result["temporary_copy_verified"] and not written[0].exists()
    assert [f["resolved"] for f in result["files"]] == ["x=4\ny=2\nz=3\n", "b=3\n"]
    assert "+x=4" in result["files"][0]["diff"]


def test_multi_file_and_determinism():
    report, conflicts = fixture()
    for agent, src in zip(patches.AGENTS, ("v=5", "v=6")):
        report["agents"][agent]["files"].append(
            {"path": "two.py", "baseline_source": "v=4", "agent_source": src})
    with pytest.raises(PatchError, match="Unclassified"):
        build_plan(report, conflicts)
    conflicts["findings"].append({
        name: {**row, "path": "two.py"} for name, row in conflicts["findings"][0].items()})
    plan = build_plan(report, conflicts)
    raw = json.dumps({"explanation": "Both files", "patches": [
        {"id": "S2", "code": "v=8"}, {"id": "S1", "code": "x=7"}]})
    result = stage(plan, raw)
    assert result == stage(plan, raw)
    assert [f["resolved"] for f in result["files"]] == ["x=7", "v=8"]


@pytest.mark.parametrize("raw", [
    "{}", "not JSON", response(""), response(None), response("x=2", path="../extra.py"),
    response("<<<<<<< unresolved"), response("def x("), response("x=1").replace("S1", "S2"),
    '{"explanation":"x","explanation":"y","patches":[{"id":"S1","code":"x=1"}]}',
    '{"explanation":"x","patches":[{"id":"S1","code":"x=1"},{"id":"S1","code":"x=2"}]}',
])
def test_bad_patch(raw):
    with pytest.raises(PatchError):
        stage(build_plan(*fixture()), raw)


@pytest.mark.parametrize("path", ["../sample.py", ".git/demo.py", ".env.dev.py", "C:/z.py", "x.txt"])
def test_invalid_captured_path(path):
    with pytest.raises(ValueError):
        build_plan(*fixture(path=path))


def test_new_file_deletion_and_no_execution(tmp_path):
    plan = build_plan(*fixture(left=None))
    assert stage(plan, response(None))["files"][0]["resolved"] is None
    added = build_plan(*fixture(original=None))
    sentinel = tmp_path / "never-run"
    raw = response(f"from pathlib import Path\nPath({str(sentinel)!r}).touch()")
    assert stage(added, raw)["files"][0]["original"] is None
    assert not sentinel.exists()


def test_concurrent_insertion_and_partial():
    report, conflicts = fixture("x=1\n", "a=2\nx=1\n", "b=3\nx=1\n")
    plan = build_plan(report, conflicts)
    assert stage(plan, response("a=2\nb=3"))["files"][0]["resolved"] == "a=2\nb=3\nx=1\n"
    report["partial"] = True
    with pytest.raises(PatchError):
        build_plan(report, conflicts)


@pytest.mark.parametrize("left", ["z=0\nx=2\ny=1\n", "x=2\ny=3\nz=0\n"])
def test_insertions_next_to_competing_assignment(left):
    report, conflicts = fixture("x=1\ny=1\n", left, "x=4\ny=1\n")
    for agent, row in conflicts["findings"][0].items():
        row["before"]["span"] = {"line": 1, "end_line": 1}
        line = 2 if left.startswith("z") and agent == "agent_a" else 1
        row["after"]["span"] = {"line": line, "end_line": line}
    plan = build_plan(report, conflicts)
    assert len(plan["slots"]) == 1
    assert plan["slots"][0]["original"] == "x=1\n"
    result = stage(plan, response("x=7"))
    assert result["files"][0]["resolved"] == left.replace("x=2", "x=7")


def test_disjoint_insertions_in_unrelated_file():
    report, conflicts = fixture()
    for agent, name in zip(patches.AGENTS, ("a", "b")):
        report["agents"][agent]["files"].append(
            {"path": "other.py", "baseline_source": "q=1\n", "agent_source": f"q=1\n{name}=2\n"})
    plan = build_plan(report, conflicts)
    assert len(plan["slots"]) == 1
    assert stage(plan, response("x=5"))["files"][1]["resolved"] == "q=1\na=2\nb=2\n"
