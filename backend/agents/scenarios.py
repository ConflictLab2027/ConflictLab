"""Deterministic M05 exercises. Only fixed, synthetic files enter this runner."""

import hashlib
import json
import tempfile
from pathlib import Path

from backend.agents.edit_mutation import apply_prepared_edits
from backend.agents.edit_parser import parse_agent_response
from backend.agents.edit_paths import file_identity
from backend.agents.edit_preflight import build_application_plan
from backend.agents.edit_staging import _stage_batch, write_verified_file, sha256_bytes
from backend.services.file_access_service import resolve_file_path


BASE = {
    "pricing.py": "def price(units):\n    return units * 10\n",
    "limits.py": "minimum = 1\nmaximum = 100\n",
}
# Each case specifies the intended final content of changed files only.
# None means delete. No client-provided code or paths are accepted.
CASES = {
    "separate-files": (
        "Separate files",
        "A adjusts the price. B raises the order limit.",
        {"pricing.py": "def price(units):\n    return units * 12\n"},
        {"limits.py": "minimum = 1\nmaximum = 150\n"},
    ),
    "separate-lines": (
        "Different lines in one file",
        "A raises the minimum. B changes the maximum.",
        {"limits.py": "minimum = 5\nmaximum = 100\n"},
        {"limits.py": "minimum = 1\nmaximum = 80\n"},
    ),
    "same-line": (
        "Different prices on the same line",
        "A and B choose different unit prices in the same function.",
        {"pricing.py": "def price(units):\n    return units * 12\n"},
        {"pricing.py": "def price(units):\n    return units * 15\n"},
    ),
    "delete-modify": (
        "Deletion and modification",
        "A removes limits.py. B keeps it and increases the maximum.",
        {"limits.py": None},
        {"limits.py": "minimum = 1\nmaximum = 200\n"},
    ),
    "multi-file": (
        "Two files per agent",
        "Both agents add rates.py and update pricing.py using different rates.",
        {"rates.py": "rate = 12\n",
         "pricing.py": "from rates import rate\n\ndef price(units):\n    return units * rate\n"},
        {"rates.py": "rate = 15\n",
         "pricing.py": "from rates import rate\n\ndef price(units):\n    return units * rate\n"},
    ),
}


def catalog():
    return [{"id": key, "title": case[0], "description": case[1]}
            for key, case in CASES.items()]


def digest(value):
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(encoded).hexdigest()


def _snapshot(directory):
    files = {}
    for path in sorted(directory.iterdir()):
        if path.name not in {*BASE, "rates.py"}:
            raise ValueError("Unexpected fixture entry.")
        source = resolve_file_path(directory, path.name)
        with source.open("rb") as stream:
            files[path.name] = stream.read(4096).decode("utf-8")
    return files


def _apply_case(folder, name, changes):
    root = folder / name / "source"
    root.mkdir(parents=True)
    for path, content in BASE.items():
        write_verified_file(root / path, content.encode(), sha256_bytes(content.encode()))
    before = _snapshot(root)
    if before != BASE:
        raise ValueError("Fixture baseline mismatch.")

    edits = []
    expected = before.copy()
    for path, content in changes.items():
        if content is None:
            operation = "delete"
            del expected[path]
        else:
            operation = "modify" if path in before else "create"
            expected[path] = content
        edits.append({"path": path, "operation": operation, "content": content or ""})

    proposal = parse_agent_response(json.dumps({"summary": "Fixed example", "edits": edits}))
    selected = [{"path": p, "content": content,
                 "sha256": hashlib.sha256(content.encode()).hexdigest()}
                for p, content in before.items()]
    plan = build_application_plan({
        "root": root, "task": {"id": name},
        "workspace": {"id": name, "agent_name": name, "project_id": None},
        "proposal": proposal, "result": {"effective_context": {"selected_files": selected}},
    })
    # Isolated from the live recovery namespace, task records and Git history.
    staging = root.parent / "staging"
    staging.mkdir()
    prepared = _stage_batch(plan, root, staging, file_identity(staging))
    outcome = apply_prepared_edits(prepared)
    actual = _snapshot(root)
    if actual != expected or outcome["edit_count"] != len(edits):
        raise ValueError("Fixture output mismatch.")
    return {"edits": edits, "files": actual, "sha256": digest(actual)}


def run_scenario(key):
    title, description, a, b = CASES[key]
    with tempfile.TemporaryDirectory(prefix="conflictlab_fixture_") as temp:
        folder = Path(temp).resolve(strict=True)
        if folder.parent != Path(tempfile.gettempdir()).resolve(strict=True):
            raise ValueError("Unexpected fixture storage.")
        results = {
            "agent_a": _apply_case(folder, "agent_a", a),
            "agent_b": _apply_case(folder, "agent_b", b),
        }
        for name, result in results.items():
            if _snapshot(folder / name / "source") != result["files"]:
                raise ValueError("Agent outputs are not isolated.")

    report = {
        "version": 1, "mode": "fixture", "scenario": key, "title": title,
        "description": description, "baseline": BASE.copy(), "baseline_sha256": digest(BASE),
        "agents": results, "inference_used": False, "code_executed": False,
        "registered_workspace_modified": False,
    }
    return {**report, "report_sha256": digest(report)}
