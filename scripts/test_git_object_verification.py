"""Acceptance tests for independent Git object verification."""

import copy
import tempfile

from pathlib import Path

from backend.config import settings
from backend.services.git_service import initialize_git, run_git
from backend.services.baseline_service import (
    create_baseline,
    verify_baseline,
)
from backend.services.git_object_verifier import (
    verify_committed_objects,
)

passed = 0


def check(condition, message):

    global passed

    assert condition, message

    passed += 1

    print(f"[PASS] {message}")


root = settings.workspaces_dir / "original"
root.mkdir(parents=True, exist_ok=True)

with tempfile.TemporaryDirectory(
    prefix="object_test_",
    dir=root,
) as directory:

    workspace = Path(directory).resolve()

    main = workspace / "main.py"
    binary = workspace / "sample.bin"

    original = b"print('Conflict Lab')\r\n"

    main.write_bytes(original)
    binary.write_bytes(bytes(range(256)))

    initialize_git(workspace)

    baseline = create_baseline(workspace)

    check(
        verify_committed_objects(workspace, baseline),
        "Committed file contents verified",
    )

    result = verify_baseline(workspace, baseline)

    check(
        result["committed_objects_valid"],
        "Independent object verification integrated",
    )

    check(
        result["integrity_valid"],
        "Complete baseline integrity verified",
    )

    check(
        verify_committed_objects(workspace, baseline),
        "Binary data and CRLF line endings preserved",
    )

    main.write_bytes(b"print('Modified')\n")

    result = verify_baseline(workspace, baseline)

    check(
        not result["integrity_valid"],
        "Working file modification detected",
    )

    check(
        result["committed_objects_valid"],
        "Committed snapshot remains unchanged",
    )

    main.write_bytes(original)

    check(
        verify_baseline(workspace, baseline)["integrity_valid"],
        "Restored working file verified",
    )

    altered = copy.deepcopy(baseline)
    altered["files"][0]["sha256"] = "0" * 64

    check(
        not verify_committed_objects(workspace, altered),
        "Incorrect committed file hash rejected",
    )

    altered = copy.deepcopy(baseline)
    altered["files"][0]["size"] += 1

    check(
        not verify_committed_objects(workspace, altered),
        "Incorrect committed file size rejected",
    )

    altered = copy.deepcopy(baseline)
    altered["files"].pop()

    check(
        not verify_committed_objects(workspace, altered),
        "Incomplete baseline manifest rejected",
    )

    altered = copy.deepcopy(baseline)
    altered["commit_id"] = "0" * 40

    check(
        not verify_committed_objects(workspace, altered),
        "Missing Git commit rejected",
    )

    main.unlink()
    binary.unlink()

    result = verify_baseline(workspace, baseline)

    check(
        not result["integrity_valid"],
        "Empty working repository detected",
    )

    check(
        len(result["deleted_files"]) == 2,
        "All deleted files correctly reported",
    )

    check(
        result["committed_objects_valid"],
        "Committed snapshot survives working file deletion",
    )

    main.write_bytes(original)
    binary.write_bytes(bytes(range(256)))

    check(
        verify_baseline(workspace, baseline)["integrity_valid"],
        "Complete repository restoration verified",
    )

print("\n===== GIT OBJECT VERIFICATION TEST SUMMARY =====")
print(f"Passed: {passed}/15")
print(f"Failed: {15 - passed}")
