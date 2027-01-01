"""Functional tests for baseline-relative file addition detection."""

import hashlib
import json
import tempfile
from pathlib import Path
from unittest.mock import patch

from backend.change_detector.workspace_scanner import (
    scan_agent_workspace,
)

from backend.change_detector.baseline_comparator import (
    compare_file_additions,
    ChangeDetectionError,
)

from backend.change_detector.addition_detector import (
    detect_file_additions,
)


passed = 0


def check(condition, message):
    global passed
    assert condition, message
    passed += 1
    print(f"[PASS] {message}")


def rejected(function, message):
    try:
        function()
    except ChangeDetectionError:
        check(True, message)
    else:
        raise AssertionError(message)


with tempfile.TemporaryDirectory() as temp:

    root = Path(temp)
    agent_a = root / "agent_a"
    agent_b = root / "agent_b"

    agent_a.mkdir()
    agent_b.mkdir()

    repository_id = "a" * 32

    workspace_a = {
        "repository_id": repository_id,
        "agent_name": "agent_a",
        "workspace_path": str(agent_a),
    }

    workspace_b = {
        "repository_id": repository_id,
        "agent_name": "agent_b",
        "workspace_path": str(agent_b),
    }

    for directory in (agent_a, agent_b):
        (directory / "main.py").write_bytes(b"print('Hello')\n")
        (directory / "README.md").write_bytes(b"# Test")
        (directory / ".git").mkdir()
        (directory / ".git" / "config").write_bytes(b"metadata")

    with patch(
        "backend.change_detector.workspace_scanner.validate_agent_workspace",
        return_value=agent_a,
    ):
        initial = scan_agent_workspace(workspace_a)

    check(initial["file_count"] == 2, "Initial file count correct")

    check(
        all(not f["path"].startswith(".git/") for f in initial["files"]),
        "Git metadata excluded",
    )

    canonical = json.dumps(
        initial["files"],
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")

    baseline = {
        "files": initial["files"],
        "manifest_hash": hashlib.sha256(canonical).hexdigest(),
        "commit_id": "b" * 40,
    }

    result = compare_file_additions(baseline, initial)

    check(result["added_count"] == 0, "Unchanged workspace has no additions")
    check(result["added_files"] == [], "Empty addition list correct")

    content = b"def validate():\n    return True\n"

    (agent_a / "validation.py").write_bytes(content)
    (agent_a / "utils").mkdir()
    (agent_a / "utils" / "helpers.py").write_bytes(b"# Helper")
    (agent_a / "empty.txt").touch()

    (agent_b / "logging_utils.py").write_bytes(b"# Logging")

    with patch(
        "backend.change_detector.workspace_scanner.validate_agent_workspace",
        return_value=agent_a,
    ):
        snapshot_a = scan_agent_workspace(workspace_a)

    with patch(
        "backend.change_detector.workspace_scanner.validate_agent_workspace",
        return_value=agent_b,
    ):
        snapshot_b = scan_agent_workspace(workspace_b)

    result_a = compare_file_additions(baseline, snapshot_a)
    result_b = compare_file_additions(baseline, snapshot_b)

    paths_a = [f["path"] for f in result_a["added_files"]]
    paths_b = [f["path"] for f in result_b["added_files"]]

    check(result_a["added_count"] == 3, "Agent A additions detected")
    check(result_b["added_count"] == 1, "Agent B additions detected")
    check("validation.py" in paths_a, "Root-level addition detected")
    check("utils/helpers.py" in paths_a, "Nested addition detected")
    check("empty.txt" in paths_a, "Empty file addition detected")
    check("logging_utils.py" not in paths_a, "Agent B addition isolated")
    check("validation.py" not in paths_b, "Agent A addition isolated")
    check(paths_a == sorted(paths_a), "Addition paths sorted")

    added = next(
        f for f in result_a["added_files"]
        if f["path"] == "validation.py"
    )

    check(added["size"] == len(content), "Added file size correct")

    check(
        added["sha256"] == hashlib.sha256(content).hexdigest(),
        "Added file SHA-256 correct",
    )

    check(added["change_type"] == "added", "Change type correct")
    check(result_a["added_bytes"] == len(content) + 8, "Total added bytes correct")

    (agent_a / "main.py").write_bytes(b"print('Modified')\n")
    (agent_a / "README.md").unlink()

    with patch(
        "backend.change_detector.workspace_scanner.validate_agent_workspace",
        return_value=agent_a,
    ):
        changed = scan_agent_workspace(workspace_a)

    result = compare_file_additions(baseline, changed)

    check(result["added_count"] == 3, "Modification and deletion do not inflate additions")

    check(
        "main.py" not in [f["path"] for f in result["added_files"]],
        "Modified baseline file not classified as added",
    )

    rejected(
        lambda: compare_file_additions(
            {**baseline, "manifest_hash": "invalid"},
            snapshot_a,
        ),
        "Corrupted baseline hash rejected",
    )

    rejected(
        lambda: compare_file_additions(
            baseline,
            {
                **snapshot_a,
                "files": snapshot_a["files"] + snapshot_a["files"],
            },
        ),
        "Duplicate workspace paths rejected",
    )

    workspace_a["baseline_commit"] = baseline["commit_id"]
    workspace_a["baseline_hash"] = baseline["manifest_hash"]

    module = "backend.change_detector.addition_detector"

    with patch(
        module + ".get_repository",
        return_value={"id": repository_id},
    ), patch(
        module + ".get_baseline",
        return_value=baseline,
    ), patch(
        module + ".get_agent_workspace",
        return_value=workspace_a,
    ), patch(
        module + ".scan_agent_workspace",
        return_value=snapshot_a,
    ):

        service_result = detect_file_additions(1, "agent_a")

        check(service_result["project_id"] == 1, "Project identity preserved")
        check(service_result["added_count"] == 3, "Detection service works")

        check(
            service_result["baseline_commit"] == baseline["commit_id"],
            "Baseline commit preserved",
        )

        workspace_a["baseline_commit"] = "invalid"

        rejected(
            lambda: detect_file_additions(1, "agent_a"),
            "Mismatched baseline commit rejected",
        )

        workspace_a["baseline_commit"] = baseline["commit_id"]
        workspace_a["baseline_hash"] = "invalid"

        rejected(
            lambda: detect_file_additions(1, "agent_a"),
            "Mismatched baseline hash rejected",
        )

    rejected(
        lambda: detect_file_additions(1, "unknown"),
        "Unsupported agent rejected",
    )

    check(
        (agent_a / "validation.py").read_bytes() == content,
        "Detection preserves added file contents",
    )

    check(
        (agent_b / "main.py").read_bytes() == b"print('Hello')\n",
        "Agent B source remains unchanged",
    )


print("\n===== FILE ADDITION DETECTION TEST SUMMARY =====")
print(f"Passed: {passed}/28")
print("Failed: 0")
