"""Agent workspace database acceptance tests."""

import sqlite3
import tempfile

from pathlib import Path
from uuid import uuid4
from unittest.mock import patch

from backend.database import initialize_database, get_connection
from backend.services.workspace_database import (
    initialize_workspace_database,
    save_agent_workspace,
    get_agent_workspace,
    list_agent_workspaces
)

passed = 0


def check(condition, message):
    global passed
    assert condition, message
    passed += 1
    print(f"[PASS] {message}")


def expect_rejection(workspace, message):
    try:
        save_agent_workspace(workspace)
    except sqlite3.IntegrityError:
        check(True, message)
    else:
        raise AssertionError(message)


with tempfile.TemporaryDirectory() as temporary:

    database = Path(temporary) / "test.db"

    with patch("backend.database.DATABASE_PATH", database):

        initialize_database()
        initialize_workspace_database()

        repository_id = uuid4().hex

        with get_connection() as connection:

            cursor = connection.execute(
                "INSERT INTO projects (name) VALUES (?)",
                ("Workspace Database Test",)
            )

            project_id = cursor.lastrowid

            connection.execute("""
                INSERT INTO repositories (
                    id, project_id, name,
                    source_type, workspace_path
                )
                VALUES (?, ?, ?, ?, ?)
            """, (
                repository_id,
                project_id,
                "Test Repository",
                "local",
                str(Path(temporary) / "original")
            ))

        workspace = {
            "id": uuid4().hex,
            "repository_id": repository_id,
            "agent_name": "agent_a",
            "workspace_path": str(Path(temporary) / "agent_a"),
            "baseline_commit": "a" * 40,
            "baseline_hash": "b" * 64,
            "branch_name": "agent-a",
            "status": "ready"
        }

        saved = save_agent_workspace(workspace)

        check(saved is not None, "Workspace metadata saved")

        check(
            saved["id"] == workspace["id"],
            "Workspace identifier preserved"
        )

        check(
            saved["repository_id"] == repository_id,
            "Repository relationship preserved"
        )

        check(
            saved["agent_name"] == "agent_a",
            "Agent identity preserved"
        )

        check(
            saved["workspace_path"] == workspace["workspace_path"],
            "Workspace path preserved"
        )

        check(
            saved["baseline_commit"] == workspace["baseline_commit"],
            "Baseline commit preserved"
        )

        check(
            saved["baseline_hash"] == workspace["baseline_hash"],
            "Baseline hash preserved"
        )

        check(
            saved["branch_name"] == "agent-a",
            "Branch name preserved"
        )

        check(saved["status"] == "ready", "Workspace status preserved")

        check(
            bool(saved["created_at"]) and bool(saved["updated_at"]),
            "Workspace timestamps recorded"
        )

        expect_rejection(
            {
                **workspace,
                "id": uuid4().hex,
                "workspace_path": str(Path(temporary) / "duplicate")
            },
            "Duplicate agent workspace rejected"
        )

        expect_rejection(
            {
                **workspace,
                "id": uuid4().hex,
                "agent_name": "agent_c",
                "workspace_path": str(Path(temporary) / "agent_c")
            },
            "Unsupported agent rejected"
        )

        expect_rejection(
            {
                **workspace,
                "id": uuid4().hex,
                "repository_id": uuid4().hex,
                "workspace_path": str(Path(temporary) / "unknown")
            },
            "Invalid repository relationship rejected"
        )

        expect_rejection(
            {
                **workspace,
                "id": uuid4().hex,
                "agent_name": "agent_b"
            },
            "Duplicate physical workspace path rejected"
        )

        initialize_workspace_database()

        check(
            get_agent_workspace(repository_id, "agent_a") == saved,
            "Database reinitialization preserves workspace"
        )

        check(
            len(list_agent_workspaces(repository_id)) == 1,
            "Repository workspace listing verified"
        )

        check(
            get_agent_workspace(repository_id, "agent_b") is None,
            "Missing workspace handled correctly"
        )

        check(
            list_agent_workspaces(uuid4().hex) == [],
            "Unknown repository returns empty workspace list"
        )

print("\n===== WORKSPACE DATABASE TEST SUMMARY =====")
print(f"Passed: {passed}/18")
print(f"Failed: {18 - passed}")
