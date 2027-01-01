import json

import pytest

from backend.ast_engine import analysis


def parse(source):
    return analysis.analyze_source(source, "pkg/demo.py")


def test_symbols_and_scopes():
    report = parse("""from .handlers import run as start
import sys
count: int = 2
@register(mode="x")
class Runner(Base[T], metaclass=Meta):
    @staticmethod
    async def work(x: int, /, y=1, *, verbose=False) -> int:
        def local():
            return start(x)
        return await api.run(local())

def repeat(): pass
def repeat(): pass
async def load(): pass
""")
    assert report["status"] == "ok"
    symbols = report["symbols"]
    assert [s["kind"] for s in symbols] == [
        "class", "async_method", "function", "function", "function", "async_function"]
    assert symbols[2]["id"] == "pkg/demo.py::Runner.work.local"
    assert symbols[4]["id"] == "pkg/demo.py::repeat#2"
    assert not symbols[1]["module_level"] and symbols[0]["module_level"]
    nodes = report["nodes"]
    cls = nodes[symbols[0]["node"]]["detail"]
    assert cls["bases"] == ["Base[T]"] and cls["keywords"] == ["metaclass=Meta"]
    method = nodes[symbols[1]["node"]]["detail"]
    assert method["signature"] == "async def work(x: int, /, y=1, *, verbose=False) -> int"
    assert method["decorators"] == ["staticmethod"]
    assert {(n["detail"]["callee"], n["scope"]) for n in nodes if n["kind"] == "Call"} == {
        ("register", "pkg/demo.py::"), ("start", symbols[2]["id"]),
        ("api.run", symbols[1]["id"]), ("local", symbols[1]["id"])}
    imported = next(n for n in nodes if n["kind"] == "ImportFrom")
    assert imported["detail"] == {"imports": [{"name": "run", "alias": "start"}],
                                  "module": "handlers", "level": 1}
    assert [n["detail"]["value"] for n in nodes if n["kind"] == "Return"] == [
        "start(x)", "await api.run(local())"]
    assert json.loads(json.dumps(report, allow_nan=False)) == report


def test_assignments_and_python312():
    report = parse("type Pair[T] = tuple[T, T]\na, *b = values\na += 1\nif (z := a): pass")
    assert [n["detail"]["targets"] for n in report["nodes"] if "targets" in n["detail"]] == [
        ["Pair"], ["a", "b"], ["a"], ["z"]]


def test_unicode_locations_and_preorder():
    nodes = parse("\u00e9 = 2; answer = 40 + \u00e9")["nodes"]
    second = nodes[nodes[0]["fields"]["body"][1]["node"]]
    assert second["span"]["column"] == len("\u00e9 = 2; ".encode())
    assert second["position"] == 1
    assert all(n["parent"] < n["id"] for n in nodes[1:])


def test_fingerprints_ignore_formatting_and_comments():
    a = parse("def f(): return 1 + 2")
    b = parse("# comment\n\ndef f():\n    return (1+2)\n")
    assert a["source_sha256"] != b["source_sha256"]
    assert a["fingerprint"] == b["fingerprint"]
    assert a["symbols"][0]["fingerprint"] == b["symbols"][0]["fingerprint"]
    assert a["fingerprint"] != parse("def f(): return 1 - 2")["fingerprint"]
    assert parse("a = 1")["fingerprint"] != parse("a = '1'")["fingerprint"]


@pytest.mark.parametrize("source", ["def bad(:", "return 5", "a = 1\x00", "if True:\npass"])
def test_invalid(source):
    result = parse(source)
    assert result["status"] == "invalid" and result["error"]["message"]
    assert result["nodes"] == [] and result["fingerprint"] is None


def test_no_import_or_execution(tmp_path):
    target = tmp_path / "must-not-exist"
    source = f"from pathlib import Path\nPath({str(target)!r}).touch()\nimport nonexistent_module_123"
    assert parse(source)["status"] == "ok"
    assert not target.exists()


@pytest.mark.parametrize("source", [" " * (analysis.MAX_BYTES + 1), "1+" * 150 + "1",
                                    "x=0\n" * 6000])
def test_budget(source):
    with pytest.raises(analysis.AnalysisLimit):
        parse(source)


def test_json_literals_and_empty_module():
    assert len(parse("")["nodes"]) == 1
    json.dumps(parse(r"x = (b'bytes', 2j, ..., 1e999, '\ud800')"), allow_nan=False).encode()


def test_escaped_surrogate_is_not_a_literal_backslash():
    escaped = parse(r"x = '\ud800'")
    literal = parse(r"x = '\\ud800'")
    assert escaped["fingerprint"] != literal["fingerprint"]
    json.dumps(escaped, ensure_ascii=False).encode("utf-8")


def test_large_literals_and_repeated_scope_are_bounded():
    with pytest.raises(analysis.AnalysisLimit, match="Integer"):
        parse("x = 0x" + "f" * 4100)
    with pytest.raises(analysis.AnalysisLimit, match="detail"):
        parse("class " + "A" * 5000 + ":\n" + "    x = 0\n" * 120)
