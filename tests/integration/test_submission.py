"""Local release consistency checks. These tests do not start an application or run proposals."""
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DOC = ROOT / "docs/submission"


def test_release_index():
    index = (DOC / "README.md").read_text(encoding="utf-8")
    roadmap = (ROOT / "frontend/scripts/roadmap.js").read_text(encoding="utf-8")
    for i in range(1, 23):
        key = f"M16.{i:02}"
        assert roadmap.count(key) == index.count(key) == 1
    for path in DOC.glob("*.md"):
        for href in re.findall(r"\]\(([^)]+)\)", path.read_text(encoding="utf-8")):
            if not href.startswith(("http:", "https:")):
                target = (path.parent / href).resolve()
                assert target.is_relative_to(ROOT) and target.is_file(), href


def test_route_catalog():
    from backend.main import app
    catalog = json.loads((DOC / "openapi.json").read_bytes())
    assert app.openapi() == catalog
    guide = (DOC / "API.md").read_text(encoding="utf-8")
    for path, methods in catalog["paths"].items():
        for method in methods:
            assert f"| {method.upper()} | `{path}` |" in guide


def test_report_counts():
    from backend.benchmark.reports import archive
    assert archive() == (ROOT / "research/results/m14-evidence.zip").read_bytes()
    def rows(name):
        with (ROOT / "research/metrics" / name).open(encoding="utf-8") as f:
            return list(csv.DictReader(f))
    cases = rows("decisions.csv")
    assert len(cases) == len({c["id"] for c in cases}) == 60
    assert sum(c["label"] == "conflict" for c in cases) == 50
    assert all(c["ast"] == c["label"] for c in cases)
    assert [c["family"] for c in cases if c["git"] != c["label"]] == ["dependency"] * 10
    outcomes = rows("outcomes.csv")
    assert len(outcomes) == 8
    for method, successes in [("slm_only", 2), ("ast_assisted", 0)]:
        group = [o for o in outcomes if o["method"] == method]
        assert len(group) == 4
        assert sum(o["success"] == "True" for o in group) == successes
