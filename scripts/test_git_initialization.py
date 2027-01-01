"""Tests for internal Git initialization."""

import tempfile
from pathlib import Path

from backend.config import settings
from backend.services.git_service import (
    initialize_git,
    run_git,
    GitServiceError,
)

root = settings.workspaces_dir / "original"
root.mkdir(parents=True, exist_ok=True)

with tempfile.TemporaryDirectory(dir=root) as temporary:

    workspace = Path(temporary)
    source = workspace / "main.py"
    source.write_text("print('Hello Conflict Lab')", encoding="utf-8")
    original = source.read_bytes()

    result = initialize_git(str(workspace))

    assert result["git_initialized"] is True
    print("[PASS] Git initialized successfully")

    assert (workspace / ".git").is_dir()
    print("[PASS] Git metadata created")

    assert run_git(workspace, "rev-parse", "--is-inside-work-tree") == "true"
    print("[PASS] Valid Git repository")

    assert run_git(workspace, "symbolic-ref", "--short", "HEAD") == "main"
    print("[PASS] Default branch is main")

    assert run_git(workspace, "config", "--local", "user.name") == "Conflict Lab"
    print("[PASS] Local Git username configured")

    assert run_git(workspace, "config", "--local", "user.email") == "conflictlab@localhost"
    print("[PASS] Local Git email configured")

    assert run_git(workspace, "config", "--local", "core.autocrlf") == "false"
    print("[PASS] Automatic line-ending conversion disabled")

    assert source.read_bytes() == original
    print("[PASS] Original file content preserved")

    try:
        initialize_git(str(workspace))
    except GitServiceError:
        print("[PASS] Duplicate initialization rejected")
    else:
        raise AssertionError("Duplicate initialization accepted")

with tempfile.TemporaryDirectory() as temporary:
    try:
        initialize_git(temporary)
    except GitServiceError:
        print("[PASS] External workspace rejected")
    else:
        raise AssertionError("External workspace accepted")

try:
    initialize_git("relative/path")
except GitServiceError:
    print("[PASS] Relative workspace rejected")
else:
    raise AssertionError("Relative workspace accepted")

print("\n===== GIT INITIALIZATION TEST SUMMARY =====")
print("Passed: 11/11")
print("Failed: 0")
