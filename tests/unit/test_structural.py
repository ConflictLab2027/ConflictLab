"""M07 pure tree comparisons. No application startup or workspace access."""

import json

import pytest

from backend.ast_engine.analysis import analyze_source
from backend.change_detector.structural import compare_trees, mark_identical


def tree(source):
    return analyze_source(source, "pkg/file.py") if source is not None else None


def changes(a, b):
    return compare_trees(tree(a), tree(b))


def test_formatting_and_comments():
    a = "def f(x): return g(x + 1)"
    b = "# comments\r\n\r\ndef f( x ):\r\n    return g((x+1))  # extra"
    assert changes(a, b) == []


def test_added_removed_and_modified_functions():
    a = "def old(): return 0\ndef f(): return 1"
    b = "async def fresh(): return 3\ndef f(): return 2"
    rows = changes(a, b)
    assert {(r["kind"], r["change"]) for r in rows} == {
        ("function", "added"), ("function", "deleted"), ("function", "modified")}
    assert json.loads(json.dumps(rows)) == rows


def test_signature_inheritance_and_source_ranges():
    a = "class C(A):\n    @property\n    def x(self): return 1"
    b = "\nclass C(B):\n    @property\n    def x(self, *, n: int = 1) -> int: return n"
    rows = {r["kind"]: r for r in changes(a, b)}
    assert set(rows) == {"class", "method", "inheritance", "signature"}
    sig = rows["signature"]
    assert sig["scope"] == "pkg/file.py::C.x"
    assert sig["before"]["span"]["line"] == 2
    assert sig["after"]["span"]["line"] == 3
    assert sig["after"]["span"]["end_line"] == 4


def test_body_change_does_not_change_signature():
    rows = changes("async def f(x): return x", "async def f(x): return 0")
    assert [r["kind"] for r in rows] == ["function"]


def test_import_variables_and_calls():
    rows = changes("from . import a\nx: int = old(1)", "from . import b\nx: int = new(2)")
    assert {r["kind"] for r in rows} == {"import", "variable", "call"}
    assert all(r["change"] == "modified" for r in rows)
    call = next(r for r in rows if r["kind"] == "call")
    assert call["before"]["name"] == "old" and call["after"]["name"] == "new"


def test_repeated_calls_and_shadowed_targets():
    a = "x = 0\ndef f():\n    x = 1\n    log(1)\n    log(2)"
    b = "x = 0\ndef f():\n    x = 2\n    log(0)\n    log(1)\n    log(2)"
    rows = changes(a, b)
    calls = [r for r in rows if r["kind"] == "call"]
    assert len(calls) == 1 and calls[0]["change"] == "added"
    assert calls[0]["after"]["span"]["line"] == 4
    assert [r["scope"] for r in rows if r["kind"] == "variable"] == ["pkg/file.py::f"]


def test_unique_rename_includes_subtree():
    a = "class Before:\n    def f(self): return run()"
    row, = changes(a, a.replace("Before", "After"))
    assert row["change"] == "possible_rename"
    assert row["before"]["name"].endswith("Before")
    assert row["after"]["name"].endswith("After")


def test_ambiguous_or_edited_renames_not_asserted():
    rows = changes("def a(): pass\ndef b(): pass", "def c(): pass\ndef d(): pass")
    assert sorted(r["change"] for r in rows) == ["added", "added", "deleted", "deleted"]
    assert all(r["change"] != "possible_rename" for r in
               changes("def a(): return 1", "def b(): return 2"))


def test_matching_agent_edits_in_otherwise_different_files():
    a = "x = 1\ny = 1"
    left = changes(a, "x = 2\ny = 3")
    right = changes(a, "# shifted\nx=2\ny=4")
    assert mark_identical(left, right) == 1
    assert [r["identical"] for r in left] == [True, False]
    assert [r["identical"] for r in right] == [True, False]


def test_independent_identical_signature_but_different_body():
    a = "def f(): pass"
    left = changes(a, "def f(x): return 1")
    right = changes(a, "def f(x): return 2")
    assert mark_identical(left, right) == 1
    assert [r["kind"] for r in right if r["identical"]] == ["signature"]


def test_invalid_inputs_are_not_deletions():
    with pytest.raises(ValueError):
        changes("def f(): pass", "def f(")
    with pytest.raises(ValueError):
        compare_trees(tree("x=1"), analyze_source("x=2", "other.py"))


def test_new_deleted_and_reordered_modules():
    assert changes(None, "")[0]["change"] == "added"
    assert changes("", None)[0]["change"] == "deleted"
    assert changes("init()\nrun()", "run()\ninit()")[0]["kind"] == "module"
    assert changes("assert True", "assert False")[0]["kind"] == "statement"


def test_matching_insertion_depends_on_structural_position():
    base = "def f():\n    prepare()\n    finish()"
    early = base.replace("prepare()", "log()\n    prepare()")
    late = base + "\n    log()"
    assert mark_identical(changes(base, early), changes(base, late)) == 0
    assert mark_identical(changes(base, early), changes(base, "# comment\n" + early)) == 2


def test_module_reordering_is_visible_alongside_other_edits():
    rows = changes("x=1\nx=2\ny=3", "x=2\nx=1\ny=4")
    assert {r["kind"] for r in rows} == {"module", "variable"}
