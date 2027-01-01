"""Positive and negative rule cases using actual M06 trees and M07 comparisons."""

import hashlib
import json

import pytest

from backend.ast_engine.analysis import analyze_source
from backend.change_detector.structural import compare_trees, mark_identical
from backend.conflict_detector.engine import detect


def scan(base, left, right):
    def files(source):
        if isinstance(source, dict):
            return source
        return {} if source is None else {"demo.py": source}

    def digest(source):
        return None if source is None else hashlib.sha256(source.encode()).hexdigest()

    baseline = files(base)
    inputs = dict(agent_a=files(left), agent_b=files(right))
    report = {"baseline_commit": "a" * 40, "baseline_hash": "b" * 64, "partial": False,
              "project_id": 1, "identical_pairs": 0,
              "agents": {name: {"files": [], "error": None, "omitted": 0} for name in inputs}}
    for path in sorted(baseline.keys() | inputs["agent_a"].keys() | inputs["agent_b"].keys()):
        original = baseline.get(path)
        before = analyze_source(original, path) if original is not None else None
        pair = []
        for agent, version in inputs.items():
            source = version.get(path)
            records = []
            if original != source:
                after = analyze_source(source, path) if source is not None else None
                records = compare_trees(before, after)
                report["agents"][agent]["files"].append({
                    "path": path, "baseline_source": original, "agent_source": source,
                    "baseline_sha256": digest(original), "agent_sha256": digest(source),
                    "status": "changed" if records else "unchanged_ast", "records": records})
            pair.append(records)
        report["identical_pairs"] += mark_identical(*pair)
    return detect(report)


@pytest.mark.parametrize("code,base,a,b", [
    ("C01", "def f(): return 0", "def f(): return 1", "def f(): return 2"),
    ("C02", "class C:\n def f(self): pass", "class C:\n def f(self): return 1",
     "class C:\n def f(self): return 2"),
    ("C03", "def f(): pass", "", "def f(): return 1"),
    ("C04", "", "def f(): return 1", "def f(): return 2"),
    ("C05", "def f(x): pass", "def f(x,y): pass", "def f(x,z): pass"),
    ("C06", "def f(x): pass", "def f(x,y): pass", "def f(x): pass\nf(1)"),
    ("C07", "", "import math as engine", "import time as engine"),
    ("C08", "x=0", "x=1", "x=2"),
    ("C09", "def f(): pass", "def g(): pass", "def f(): pass\nf()"),
    ("C10", "class C: pass", "class C(A): pass", "class C(B): pass"),
    ("C11", "x=0", None, "x=2"),
    ("C12", "def f(): return 1", "def f(): return 2", "def f(): return 1\ny=f()"),
])
def test_rule_and_agent_symmetry(code, base, a, b):
    report = scan(base, a, b)
    assert report["status"] == "review"
    finding, = report["findings"]
    assert finding["rule"] == code and finding["explanation"] and finding["id"]
    assert report["severity_counts"] == {finding["severity"]: 1}
    assert scan(base, a, b) == report
    reverse, = scan(base, b, a)["findings"]
    assert reverse["rule"] == code and reverse["agent_b"] == finding["agent_a"]


@pytest.mark.parametrize("base,a,b", [
    ("x=1", "x=2", "x = 2 # same"),
    ("x=1", "x=1 # unchanged", "x=2"),
    ("x=1", None, None),
    (None, "x=1", "# same\nx=1"),
    ("", "import os", "import time"),
    ("", "def f(): pass", "def g(): pass"),
    ("x=0\ny=0", "x=1\ny=0", "x=0\ny=2"),
    ("class X: pass", "class X:\n def a(self): pass", "class X:\n def b(self): pass"),
    ("def f(): pass", "def f(x): pass", "def f(): pass\ndef g(f): return f(1)"),
    ("def a(): pass\ndef b(): pass", "def a(): return 1\ndef b(): pass",
     "def a(): pass\ndef b(): return 2"),
])
def test_independent_or_compatible(base, a, b):
    result = scan(base, a, b)
    assert result["status"] == "clear" and not result["findings"]


def test_relative_import_alias_cross_file_graph():
    base = {"pkg/api.py": "def fetch(x): pass", "pkg/job.py": "from .api import fetch as load"}
    a = {**base, "pkg/api.py": "def fetch(x,y): pass"}
    b = {**base, "pkg/job.py": base["pkg/job.py"] + "\ndef run(): return load(1)"}
    report = scan(base, a, b)
    finding, = report["findings"]
    assert finding["rule"] == "C06"
    assert finding["dependency"]["target"] == "pkg.api.fetch"
    assert finding["dependency"]["source"] == "pkg/job.py::run"
    assert finding["dependency"]["line"] == 2
    assert finding["agent_a"]["path"] == "pkg/api.py"
    assert "agent_source" not in json.dumps(report)


def test_shared_signature_divergent_body():
    report = scan("def f(): pass", "def f(x): return x", "def f(x): return 42")
    assert report["identical_pairs"] == 1
    assert [r["rule"] for r in report["findings"]] == ["C01"]


@pytest.mark.parametrize("base,a,b,expected", [
    ("class C: pass", "class C(A):\n def x(self): pass", "class C(A):\n def y(self): pass", []),
    ("class C: pass", "", "class C:\n def new(self): pass", ["C03"]),
    ("", "def run(): pass", "run = 1", ["C04"]),
    ("", "import os as run", "def run(): pass", ["C04"]),
    ("print(0)", "print(1)", "print(2)", ["C11"]),
    ("def f(): pass", "def g(): pass", "def f(): return 2", ["C09"]),
    ("class A:\n def f(self): pass", "class A:\n def f(self,x): pass",
     "class A:\n def f(self): pass\n def run(self): self.f()", ["C06"]),
])
def test_additional_interactions(base, a, b, expected):
    assert [f["rule"] for f in scan(base, a, b)["findings"]] == expected


@pytest.mark.parametrize("base,a,b,expected", [
    ("a()\nb()\nc()", "c()\nb()\na()", "b()\na()\nc()", ["C11"]),
    ("", "x, y = (1, 2)", "y = 3", ["C08"]),
    ("", "d[1, 2] = 3", "d[1, 4] = 5", []),
    ("", "import os; import math as m", "import os; import time as m", ["C07"]),
])
def test_order_and_target_precision(base, a, b, expected):
    assert [f["rule"] for f in scan(base, a, b)["findings"]] == expected
