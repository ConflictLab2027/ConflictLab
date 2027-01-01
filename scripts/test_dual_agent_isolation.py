"""Dual-agent workspace isolation tests."""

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

agent_a = get_workspace_path(repository_id, "agent_a")
agent_b = get_workspace_path(repository_id, "agent_b")

with tempfile.TemporaryDirectory(dir=root) as temporary:

    source = Path(temporary).resolve()

    try:
        original = b"def calculate(x):\n    return x * 2\n"

        (source / "main.py").write_bytes(original)
        (source / "README.md").write_bytes(b"# Isolation test")

        initialize_git(source)
        baseline = create_baseline(source)

        repository = {
            "id": repository_id,
            "workspace_path": str(source)
        }

        result_a = create_agent_workspace(
            repository, baseline, "agent_a"
        )

        result_b = create_agent_workspace(
            repository, baseline, "agent_b"
        )

        check(agent_a.is_dir(), "Agent A workspace created")
        check(agent_b.is_dir(), "Agent B workspace created")

        check(
            len({source, agent_a, agent_b}) == 3,
            "Three independent workspace locations"
        )

        check(
            result_b["agent_name"] == "agent_b",
            "Agent B identity verified"
        )

        check(
            result_a["baseline_commit"] == result_b["baseline_commit"]
            == baseline["commit_id"],
            "Both agents share the exact starting commit"
        )

        check(
            result_a["baseline_hash"] == result_b["baseline_hash"]
            == baseline["manifest_hash"],
            "Both agents share the exact baseline hash"
        )

        check(
            run_git(agent_a, "symbolic-ref", "--short", "HEAD")
            == "agent-a",
            "Agent A branch verified"
        )

        check(
            run_git(agent_b, "symbolic-ref", "--short", "HEAD")
            == "agent-b",
            "Agent B branch verified"
        )

        check(
            run_git(agent_b, "config", "user.name")
            == "Conflict Lab Agent B",
            "Agent B Git identity verified"
        )

        check(
            (agent_a / "main.py").read_bytes()
            == (agent_b / "main.py").read_bytes()
            == original,
            "Identical starting source contents"
        )

        check(
            not os.path.samefile(
                agent_a / "main.py", agent_b / "main.py"
            ),
            "Agent source files physically independent"
        )

        check(
            not os.path.samefile(
                source / "main.py", agent_b / "main.py"
            ),
            "Agent B independent from original"
        )

        check(
            not run_git(agent_b, "remote"),
            "Agent B has no original Git remote"
        )

        check(
            not (
                agent_b / ".git" / "objects" / "info" / "alternates"
            ).exists(),
            "Agent B has independent Git object storage"
        )

        content_a = b"def calculate(x):\n    return x * 3\n"
        content_b = b"def calculate(x):\n    return x * 4\n"

        (agent_a / "main.py").write_bytes(content_a)

        check(
            (agent_b / "main.py").read_bytes() == original,
            "Agent A modification does not affect Agent B"
        )

        (agent_b / "main.py").write_bytes(content_b)

        check(
            (agent_a / "main.py").read_bytes() == content_a,
            "Agent B modification does not affect Agent A"
        )

        check(
            (source / "main.py").read_bytes() == original,
            "Original source remains unchanged"
        )

        check(
            (agent_a / "main.py").read_bytes()
            != (agent_b / "main.py").read_bytes(),
            "Independent conflicting modifications supported"
        )

        (agent_b / "new_file.py").write_bytes(b"print('Agent B')")

        check(
            not (agent_a / "new_file.py").exists()
            and not (source / "new_file.py").exists(),
            "Agent B file addition isolated"
        )

        (agent_b / "README.md").unlink()

        check(
            (agent_a / "README.md").exists()
            and (source / "README.md").exists(),
            "Agent B file deletion isolated"
        )

        check(
            verify_baseline(source, baseline)["integrity_valid"],
            "Original baseline remains verified"
        )

        try:
            create_agent_workspace(repository, baseline, "agent_b")
        except AgentWorkspaceError:
            check(True, "Duplicate Agent B workspace rejected")
        else:
            raise AssertionError("Duplicate workspace accepted")

        try:
            create_agent_workspace(repository, baseline, "agent_c")
        except AgentWorkspaceError:
            check(True, "Unsupported agent rejected")
        else:
            raise AssertionError("Unsupported agent accepted")

    finally:
        for path in (agent_a, agent_b, source):
            if path.exists():
                cleanup_workspace(path)

check(
    all(not path.exists() for path in (agent_a, agent_b, source)),
    "All temporary workspaces removed"
)

print("\n===== DUAL-AGENT ISOLATION TEST SUMMARY =====")
print(f"Passed: {passed}/24")
print(f"Failed: {24 - passed}")
