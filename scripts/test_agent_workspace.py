"""Agent A workspace creation and isolation tests."""

import os
import tempfile

from pathlib import Path
from uuid import uuid4

from backend.config import settings
from backend.services.git_service import initialize_git, run_git
from backend.services.baseline_service import create_baseline, verify_baseline
from backend.services.agent_workspace_service import (
    create_agent_workspace,
    cleanup_workspace,
    AgentWorkspaceError
)
from backend.services.workspace_paths import get_workspace_path


passed = 0


def check(condition, message):
    global passed

    assert condition, message
    passed += 1
    print(f"[PASS] {message}")


repository_id = uuid4().hex

root = settings.workspaces_dir / "original"
root.mkdir(parents=True, exist_ok=True)

destination = get_workspace_path(repository_id, "agent_a")

assert not destination.exists()

with tempfile.TemporaryDirectory(dir=root) as temporary:
    source = Path(temporary).resolve()

    try:
        original_content = b"def add(a, b):\r\n    return a + b\r\n"

        (source / "calculator.py").write_bytes(original_content)
        (source / "README.md").write_text(
            "# Workspace test", encoding="utf-8"
        )

        (source / "assets").mkdir()
        (source / "assets" / "sample.bin").write_bytes(
            bytes(range(256))
        )

        initialize_git(source)
        baseline = create_baseline(source)

        repository = {
            "id": repository_id,
            "workspace_path": str(source)
        }

        result = create_agent_workspace(repository, baseline)

        workspace = Path(result["workspace_path"])

        check(workspace.is_dir(), "Agent A workspace created")

        check(workspace != source, "Independent workspace location")

        check(result["agent_name"] == "agent_a", "Agent identity verified")

        check((workspace / ".git").is_dir(), "Independent Git repository")

        check(
            run_git(workspace, "rev-parse", "HEAD") == baseline["commit_id"],
            "Exact baseline commit preserved"
        )

        check(
            run_git(workspace, "symbolic-ref", "--short", "HEAD") == "agent-a",
            "Independent Agent A branch"
        )

        check(
            (workspace / "calculator.py").read_bytes() == original_content,
            "Python source and CRLF preserved"
        )

        check(
            (workspace / "README.md").read_bytes()
            == (source / "README.md").read_bytes(),
            "Documentation copied correctly"
        )

        check(
            (workspace / "assets" / "sample.bin").read_bytes()
            == bytes(range(256)),
            "Nested binary files preserved"
        )

        check(
            not os.path.samefile(
                source / "calculator.py",
                workspace / "calculator.py"
            ),
            "Source files are physically independent"
        )

        check(
            not run_git(workspace, "remote"),
            "No connection to original Git repository"
        )

        check(
            not (workspace / ".git" / "objects" / "info" / "alternates").exists(),
            "No shared Git object storage"
        )

        check(
            result["baseline_hash"] == baseline["manifest_hash"],
            "Baseline hash preserved in workspace metadata"
        )

        (workspace / "calculator.py").write_text(
            "print('Agent A modification')",
            encoding="utf-8"
        )

        check(
            (source / "calculator.py").read_bytes() == original_content,
            "Agent modification does not affect original"
        )

        (workspace / "new_file.py").write_text(
            "print('New file')", encoding="utf-8"
        )

        check(
            not (source / "new_file.py").exists(),
            "Agent file addition isolated"
        )

        (workspace / "README.md").unlink()

        check(
            (source / "README.md").exists(),
            "Agent file deletion isolated"
        )

        check(
            verify_baseline(source, baseline)["integrity_valid"],
            "Original baseline remains completely verified"
        )

        try:
            create_agent_workspace(repository, baseline)
        except AgentWorkspaceError:
            check(True, "Duplicate workspace creation rejected")
        else:
            raise AssertionError("Duplicate workspace accepted")

    finally:
        if destination.exists():
            cleanup_workspace(destination)

        cleanup_workspace(source)

check(not destination.exists(), "Temporary agent workspace removed")
check(not source.exists(), "Temporary original repository removed")

print("\n===== AGENT A WORKSPACE TEST SUMMARY =====")
print(f"Passed: {passed}/20")
print(f"Failed: {20 - passed}")
