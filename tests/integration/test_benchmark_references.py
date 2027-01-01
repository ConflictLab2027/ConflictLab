"""Fixed, hash-checked M13 packages only. Never read model runs or application data."""
import hashlib
import json
from pathlib import Path
from textwrap import indent

import pytest

from test_validation_docker import IMAGE, docker, isolated

pytestmark = pytest.mark.skipif(not IMAGE, reason="requires the reviewed local validation image")


def load_fixed(name, digest):
    blob = (Path(__file__).resolve().parents[2] / "research" / name).read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(blob).hexdigest() != digest:
        pytest.fail("Unreviewed fixture bytes")
    return json.loads(blob)


def references():
    return load_fixed("benchmarks/fixtures.json", "a3e69b6f00844434eff2a1dd8b39f92ee3552141173ffed9410cc95c5835c99a")


def check(files, expected):
    result = docker._run_one(files, 20)
    assert result["status"] == "passed", result["output"] + result["errors"]
    assert result["tests"] == expected


def test_reference_packages(isolated):
    files, expected = {}, {}
    for item in references():
        package = "case_" + item["id"] + "/"
        files[package + "__init__.py"] = ""
        for file, text in item["reference"].items():
            files[package + file] = text
        files[package + "test_solution.py"] = item["acceptance"]
        expected[package + "test_solution.py::test_tasks"] = "passed"
    assert len(expected) == 60
    check(files, expected)


def test_fixed_controls(isolated):
    """All references pass. Each unchanged or single-edit snapshot must fail the combined criteria."""
    public = load_fixed("ground_truth/blind.json", "55554d66797b8960300bb0c79a7876597fef528e9034480f40a6179eda0585bf")
    extra = load_fixed("benchmarks/acceptance_extra.json", "adc454d12543f3416fae00165473fdda16082badd8c4f45c10a34315efdb038a")
    files, expected = {}, {}
    for case, item in zip(public["scenarios"], references(), strict=True):
        key = case["id"]
        assert key == item["id"]
        for variant in ("base", "agent_a", "agent_b", "reference"):
            package = f"{variant}_{key}/"
            source = item["reference"] if variant == "reference" else case[variant]
            files[package + "__init__.py"] = ""
            for name, text in source.items():
                files[package + name] = text
            acceptance = item["acceptance"]
            # Put imports inside the check so an absent helper is an observed rejection,
            # never a pytest collection failure. Preserve the original v1 gap as evidence.
            def probe(test):
                body = indent(test + "\ntest_tasks()\n", "    ")
                return ("def accepts():\n    try:\n" + indent(body, "    ") +
                        "    except (ImportError, AttributeError, AssertionError, TypeError):\n"
                        "        return False\n    return True\n")
            passes = variant == "reference"
            original_pass = passes or (key == "68992b2d34ed" and variant == "agent_a")
            script = probe(acceptance).replace("def accepts()", "def original()")
            script += probe(acceptance + extra.get(key, ""))
            script += (f"def test_control():\n    assert original() is {original_pass}\n"
                       f"    assert accepts() is {passes}\n")
            files[package + "test_solution.py"] = script
            expected[package + "test_solution.py::test_control"] = "passed"
    assert len(expected) == 240
    check(files, expected)
