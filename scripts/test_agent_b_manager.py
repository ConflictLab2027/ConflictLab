"""Transactional workspace provisioning tests."""

import tempfile

from pathlib import Path
from uuid import uuid4
from unittest.mock import patch

from backend.config import settings
from backend.database import initialize_database, get_connection
from backend.services.git_service import initialize_git
from backend.services.baseline_service import create_baseline, verify_baseline
from backend.services.baseline_database import save_baseline
from backend.services.workspace_database import (
    initialize_workspace_database,
    get_agent_workspace
)
from backend.services.workspace_manager import provision_agent_workspace
from backend.services.agent_workspace_service import (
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


def prepare_repository(source, name):
    repository_id = uuid4().hex

    source.mkdir()

    (source / "main.py").write_bytes(b"print('Workspace test')\n")

    initialize_git(source)
    baseline = create_baseline(source)

    with get_connection() as connection:
        cursor = connection.execute(
            "INSERT INTO projects (name) VALUES (?)",
            (name,)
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
            name,
            "local",
            str(source)
        ))

    save_baseline(repository_id, baseline)

    return project_id, repository_id, baseline


with tempfile.TemporaryDirectory() as temporary:

    database = Path(temporary) / "test.db"

    root = settings.workspaces_dir / "original"

    sources = [
        root / uuid4().hex,
        root / uuid4().hex
    ]

    destinations = []

    with patch("backend.database.DATABASE_PATH", database):

        initialize_database()
        initialize_workspace_database()

        try:
            project_id, repository_id, baseline = prepare_repository(
                sources[0], "Successful Provisioning"
            )

            destination = get_workspace_path(repository_id, "agent_b")
            destinations.append(destination)

            result = provision_agent_workspace(project_id, "agent_b")

            check(result is not None, "Workspace provisioned")

            check(destination.is_dir(), "Physical workspace created")

            check(
                get_agent_workspace(repository_id, "agent_b") == result,
                "Workspace metadata persisted"
            )

            check(
                result["baseline_commit"] == baseline["commit_id"],
                "Correct baseline commit recorded"
            )

            check(
                result["status"] == "ready",
                "Workspace status ready"
            )

            with get_connection() as connection:
                count = connection.execute("""
                    SELECT COUNT(*) FROM activity_logs
                    WHERE project_id = ?
                    AND action = 'AGENT_WORKSPACE_CREATED'
                """, (project_id,)).fetchone()[0]

            check(count == 1, "Activity event recorded")

            try:
                provision_agent_workspace(project_id, "agent_b")
            except AgentWorkspaceError:
                check(True, "Duplicate provisioning rejected")
            else:
                raise AssertionError("Duplicate provisioning accepted")

            check(
                verify_baseline(sources[0], baseline)["integrity_valid"],
                "Original repository remains verified"
            )

            failed_id, failed_repo, failed_baseline = prepare_repository(
                sources[1], "Failed Provisioning"
            )

            failed_destination = get_workspace_path(
                failed_repo, "agent_b"
            )

            destinations.append(failed_destination)

            from backend.services.workspace_database import insert_agent_workspace

            def simulate_failure(connection, workspace):
                insert_agent_workspace(connection, workspace)
                raise RuntimeError("Simulated storage failure")

            with patch(
                "backend.services.workspace_manager.insert_agent_workspace",
                side_effect=simulate_failure
            ) as mocked:

                try:
                    provision_agent_workspace(failed_id, "agent_b")
                except RuntimeError as error:
                    check(
                        str(error) == "Simulated storage failure",
                        "Simulated failure reached"
                    )
                else:
                    raise AssertionError("Failure was not raised")

                check(mocked.call_count == 1, "Database insertion attempted")

            check(
                get_agent_workspace(failed_repo, "agent_b") is None,
                "Workspace metadata rolled back"
            )

            check(
                not failed_destination.exists(),
                "Incomplete physical workspace removed"
            )

            with get_connection() as connection:
                count = connection.execute("""
                    SELECT COUNT(*) FROM activity_logs
                    WHERE project_id = ?
                    AND action = 'AGENT_WORKSPACE_CREATED'
                """, (failed_id,)).fetchone()[0]

            check(count == 0, "No misleading activity event")

            check(
                verify_baseline(
                    sources[1], failed_baseline
                )["integrity_valid"],
                "Failed provisioning preserves original baseline"
            )

            try:
                provision_agent_workspace(999999, "agent_b")
            except AgentWorkspaceError:
                check(True, "Missing repository rejected")
            else:
                raise AssertionError("Missing repository accepted")

        finally:
            for path in destinations + sources:
                if path.exists():
                    cleanup_workspace(path)

check(
    all(not path.exists() for path in destinations + sources),
    "Temporary workspaces cleaned up"
)

print("\n===== AGENT B WORKSPACE MANAGER TEST SUMMARY =====")
print(f"Passed: {passed}/16")
print(f"Failed: {16 - passed}")
