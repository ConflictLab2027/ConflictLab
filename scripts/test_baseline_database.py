"""Tests for baseline database persistence and protection."""

import sqlite3
import tempfile

from pathlib import Path
from unittest.mock import patch

from backend.config import settings
from backend.database import get_connection, initialize_database

from backend.services.baseline_database import (
    initialize_baseline_database,
    save_baseline,
    get_baseline,
)

from backend.services.baseline_service import (
    create_baseline,
    verify_baseline,
)

from backend.services.git_service import initialize_git

root = settings.workspaces_dir / "original"

with tempfile.TemporaryDirectory(dir=root) as temporary:

    workspace = Path(temporary)
    database_path = workspace / "test.db"

    with patch("backend.database.DATABASE_PATH", database_path):

        initialize_database()
        initialize_baseline_database()

        source = workspace / "repository.py"
        source.write_bytes(b"print('Baseline database test')")

        # Create a separate managed workspace for source files.
        with tempfile.TemporaryDirectory(dir=root) as repository:

            repository = Path(repository)

            (repository / "main.py").write_bytes(
                source.read_bytes()
            )

            initialize_git(repository)
            baseline = create_baseline(repository)

            with get_connection() as connection:

                cursor = connection.execute("""
                    INSERT INTO projects (name)
                    VALUES ('Baseline Database Test')
                """)

                project_id = cursor.lastrowid

                connection.execute("""
                    INSERT INTO repositories (
                        id, project_id, name,
                        source_type, workspace_path
                    )
                    VALUES (?, ?, ?, ?, ?)
                """, (
                    "test-repository",
                    project_id,
                    "Test Repository",
                    "local",
                    str(repository),
                ))

            save_baseline("test-repository", baseline)
            print("[PASS] Baseline saved")

            stored = get_baseline("test-repository")

            assert stored is not None
            print("[PASS] Baseline retrieved")

            assert stored["commit_id"] == baseline["commit_id"]
            print("[PASS] Commit identifier persisted")

            assert stored["tree_id"] == baseline["tree_id"]
            print("[PASS] Tree identifier persisted")

            assert stored["manifest_hash"] == baseline["manifest_hash"]
            print("[PASS] Manifest hash persisted")

            assert stored["files"] == baseline["files"]
            print("[PASS] Complete file manifest persisted")

            assert stored["created_at"]
            print("[PASS] Capture timestamp recorded")

            assert verify_baseline(
                repository, stored
            )["integrity_valid"]
            print("[PASS] Stored baseline integrity verified")

            try:
                save_baseline("test-repository", baseline)
            except sqlite3.IntegrityError:
                print("[PASS] Duplicate baseline rejected")
            else:
                raise AssertionError("Duplicate baseline accepted")

            try:
                with get_connection() as connection:
                    connection.execute("""
                        UPDATE baselines
                        SET manifest_hash = 'modified'
                        WHERE repository_id = 'test-repository'
                    """)
            except sqlite3.IntegrityError:
                print("[PASS] Baseline modification blocked")
            else:
                raise AssertionError("Baseline modification allowed")

            try:
                with get_connection() as connection:
                    connection.execute("""
                        DELETE FROM baselines
                        WHERE repository_id = 'test-repository'
                    """)
            except sqlite3.IntegrityError:
                print("[PASS] Baseline deletion blocked")
            else:
                raise AssertionError("Baseline deletion allowed")

            assert get_baseline("test-repository") == stored
            print("[PASS] Original baseline remains unchanged")

            initialize_baseline_database()

            assert get_baseline("test-repository") == stored
            print("[PASS] Database reinitialization preserves baseline")

            assert get_baseline("nonexistent") is None
            print("[PASS] Missing baseline handled correctly")

print("\n===== BASELINE DATABASE TEST SUMMARY =====")
print("Passed: 14/14")
print("Failed: 0")
