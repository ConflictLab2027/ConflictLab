"""Tests for baseline hashing and integrity detection."""

import hashlib
import tempfile

from pathlib import Path

from backend.config import settings
from backend.services.baseline_service import (
    build_manifest,
    hash_file,
    BaselineError,
)
from backend.services.git_service import initialize_git

root = settings.workspaces_dir / "original"

with tempfile.TemporaryDirectory(dir=root) as temporary:

    workspace = Path(temporary)

    main = workspace / "main.py"
    main.write_bytes(b"print('Hello')")

    utils = workspace / "utils.py"
    utils.write_bytes(b"def add(a,b): return a+b")

    initialize_git(str(workspace))

    baseline = build_manifest(workspace)

    assert baseline["algorithm"] == "SHA-256"
    print("[PASS] SHA-256 algorithm verified")

    assert baseline["file_count"] == 2
    print("[PASS] File count verified")

    assert baseline["total_bytes"] == (
        main.stat().st_size + utils.stat().st_size
    )
    print("[PASS] Total bytes verified")

    assert len(baseline["manifest_hash"]) == 64
    print("[PASS] Manifest hash format verified")

    assert hash_file(main) == hashlib.sha256(
        main.read_bytes()
    ).hexdigest()
    print("[PASS] Individual file hash verified")

    assert baseline == build_manifest(workspace)
    print("[PASS] Deterministic manifest generation")

    assert all(
        not item["path"].startswith(".git/")
        for item in baseline["files"]
    )
    print("[PASS] Git metadata excluded")

    original = main.read_bytes()

    main.write_bytes(b"print('Modified')")

    assert build_manifest(workspace)["manifest_hash"] != baseline["manifest_hash"]
    print("[PASS] File modification detected")

    main.write_bytes(original)

    assert build_manifest(workspace) == baseline
    print("[PASS] Restored content matches baseline")

    extra = workspace / "extra.py"
    extra.write_bytes(b"print('New file')")

    assert build_manifest(workspace)["file_count"] == 3
    assert build_manifest(workspace)["manifest_hash"] != baseline["manifest_hash"]
    print("[PASS] File addition detected")

    extra.unlink()

    original_utils = utils.read_bytes()
    utils.unlink()

    assert build_manifest(workspace)["file_count"] == 1
    assert build_manifest(workspace)["manifest_hash"] != baseline["manifest_hash"]
    print("[PASS] File deletion detected")

    utils.write_bytes(original_utils)

    renamed = workspace / "helpers.py"
    utils.rename(renamed)

    assert build_manifest(workspace)["manifest_hash"] != baseline["manifest_hash"]
    print("[PASS] File rename changes manifest")

    renamed.rename(utils)

    assert build_manifest(workspace) == baseline
    print("[PASS] Complete baseline integrity restored")

    main.unlink()
    utils.unlink()

    try:
        build_manifest(workspace)
    except BaselineError:
        print("[PASS] Empty repository rejected")
    else:
        raise AssertionError("Empty repository accepted")

print("\n===== BASELINE HASHING TEST SUMMARY =====")
print("Passed: 14/14")
print("Failed: 0")
