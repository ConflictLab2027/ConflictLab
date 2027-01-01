"""Tests for baseline integrity verification."""

import tempfile

from pathlib import Path

from backend.config import settings
from backend.services.git_service import initialize_git, run_git
from backend.services.baseline_service import (
    create_baseline,
    verify_baseline,
)

root = settings.workspaces_dir / "original"

with tempfile.TemporaryDirectory(dir=root) as temporary:

    workspace = Path(temporary)

    main = workspace / "main.py"
    main.write_bytes(b"print('Conflict Lab')")

    utils = workspace / "utils.py"
    utils.write_bytes(b"def add(a,b): return a+b")

    initialize_git(workspace)

    baseline = create_baseline(workspace)

    result = verify_baseline(workspace, baseline)

    assert result["integrity_valid"]
    print("[PASS] Original baseline verified")

    assert result["manifest_valid"]
    print("[PASS] Manifest integrity verified")

    assert result["stored_manifest_valid"]
    print("[PASS] Stored manifest verified")

    assert result["commit_valid"]
    print("[PASS] Commit integrity verified")

    assert result["tag_valid"]
    print("[PASS] Baseline tag verified")

    assert result["tree_valid"]
    print("[PASS] Git tree verified")

    original = main.read_bytes()
    main.write_bytes(b"print('Modified')")

    result = verify_baseline(workspace, baseline)

    assert not result["integrity_valid"]
    assert result["modified_files"] == ["main.py"]
    print("[PASS] Modified file detected")

    main.write_bytes(original)

    extra = workspace / "extra.py"
    extra.write_bytes(b"print('New file')")

    result = verify_baseline(workspace, baseline)

    assert not result["integrity_valid"]
    assert result["added_files"] == ["extra.py"]
    print("[PASS] Added file detected")

    extra.unlink()

    original_utils = utils.read_bytes()
    utils.unlink()

    result = verify_baseline(workspace, baseline)

    assert not result["integrity_valid"]
    assert result["deleted_files"] == ["utils.py"]
    print("[PASS] Deleted file detected")

    utils.write_bytes(original_utils)

    assert verify_baseline(
        workspace, baseline
    )["integrity_valid"]
    print("[PASS] Restored repository verified")

    invalid_baseline = {
        **baseline,
        "manifest_hash": "0" * 64,
    }

    result = verify_baseline(workspace, invalid_baseline)

    assert not result["stored_manifest_valid"]
    assert not result["integrity_valid"]
    print("[PASS] Invalid stored manifest detected")

    run_git(
        workspace,
        "update-ref",
        "-d",
        "refs/tags/conflictlab-baseline",
    )

    result = verify_baseline(workspace, baseline)

    assert not result["tag_valid"]
    assert not result["integrity_valid"]
    print("[PASS] Missing baseline tag detected")

    run_git(
        workspace,
        "update-ref",
        "refs/tags/conflictlab-baseline",
        baseline["commit_id"],
    )

    assert verify_baseline(
        workspace, baseline
    )["integrity_valid"]
    print("[PASS] Restored baseline tag verified")

print("\n===== BASELINE VERIFICATION TEST SUMMARY =====")
print("Passed: 13/13")
print("Failed: 0")
