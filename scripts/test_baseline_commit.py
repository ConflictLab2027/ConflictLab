"""Tests for initial baseline commit creation."""

import tempfile
import hashlib
import subprocess

from pathlib import Path

from backend.config import settings
from backend.services.git_service import (
    initialize_git,
    run_git,
)
from backend.services.baseline_service import (
    create_baseline,
    build_manifest,
    BaselineError,
)

root = settings.workspaces_dir / "original"

with tempfile.TemporaryDirectory(dir=root) as temporary:

    workspace = Path(temporary)

    (workspace / "main.py").write_bytes(
        b"print('Conflict Lab')\r\n"
    )

    (workspace / "utils.py").write_bytes(
        b"def add(a, b): return a + b\n"
    )

    (workspace / ".gitignore").write_text(
        "utils.py\n", encoding="utf-8"
    )

    initialize_git(workspace)

    original = build_manifest(workspace)
    baseline = create_baseline(workspace)

    assert baseline["status"] == "captured"
    print("[PASS] Baseline captured")

    commit = baseline["commit_id"]

    assert len(commit) in (40, 64)
    print("[PASS] Commit identifier valid")

    assert run_git(workspace, "rev-parse", "HEAD") == commit
    print("[PASS] HEAD matches baseline commit")

    assert run_git(
        workspace, "rev-parse", "conflictlab-baseline"
    ) == commit
    print("[PASS] Baseline tag verified")

    assert run_git(
        workspace, "rev-parse", "HEAD^{tree}"
    ) == baseline["tree_id"]
    print("[PASS] Git tree verified")

    assert run_git(
        workspace, "rev-list", "--count", "HEAD"
    ) == "1"
    print("[PASS] Exactly one initial commit")

    assert baseline["manifest_hash"] == original["manifest_hash"]
    print("[PASS] Manifest hash preserved")

    assert build_manifest(workspace) == original
    print("[PASS] Working files unchanged")

    for item in baseline["files"]:

        raw = subprocess.check_output([
            "git", "-C", str(workspace),
            "cat-file", "blob",
            f"{commit}:{item['path']}"
        ])

        assert hashlib.sha256(raw).hexdigest() == item["sha256"]

    print("[PASS] Committed file bytes match SHA-256 manifest")

    assert "utils.py" in run_git(
        workspace, "ls-tree", "-r", "--name-only", "HEAD"
    ).splitlines()
    print("[PASS] Ignored source files captured")

    try:
        create_baseline(workspace)
    except BaselineError:
        print("[PASS] Duplicate baseline rejected")
    else:
        raise AssertionError("Duplicate baseline accepted")

    assert run_git(workspace, "rev-parse", "HEAD") == commit
    print("[PASS] Original baseline commit preserved")

print("\n===== BASELINE COMMIT TEST SUMMARY =====")
print("Passed: 12/12")
print("Failed: 0")
