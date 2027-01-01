"""Test repository import rollback on baseline storage failure."""

import tempfile

from pathlib import Path
from unittest.mock import patch

from backend.config import settings
from backend.database import initialize_database, get_connection
from backend.services.baseline_database import (
    initialize_baseline_database,
)
from backend.api import repositories as api

passed = 0


def check(condition, message):

    global passed

    assert condition, message
    passed += 1

    print(f"[PASS] {message}")


with tempfile.TemporaryDirectory(
    prefix="baseline_rollback_"
) as directory:

    root = Path(directory)

    database = root / "test.db"

    source = root / "sample_project"
    source.mkdir()

    original = b"print('Rollback test')\n"

    (source / "main.py").write_bytes(original)

    storage = settings.workspaces_dir / "original"

    before = set(storage.iterdir())

    with patch("backend.database.DATABASE_PATH", database):

        initialize_database()
        initialize_baseline_database()

        with get_connection() as connection:

            cursor = connection.execute(
                "INSERT INTO projects (name) VALUES (?)",
                ("Rollback Test",),
            )

            project_id = cursor.lastrowid

        request = api.LocalRepositoryImport(
            project_id=project_id,
            source_path=str(source),
        )

        endpoint = next(
            route.endpoint
            for route in api.router.routes
            if getattr(route, "path", "").endswith("/import/local")
            and "POST" in getattr(route, "methods", set())
        )

        original_insert = api.insert_baseline

        def failing_insert(*args, **kwargs):

            original_insert(*args, **kwargs)

            raise RuntimeError("Simulated baseline storage failure")

        with patch.object(
            api,
            "insert_baseline",
            side_effect=failing_insert,
        ) as mocked:

            try:

                endpoint(request)

            except RuntimeError as error:

                check(
                    str(error) == "Simulated baseline storage failure",
                    "Simulated storage failure reached",
                )

            else:

                raise AssertionError(
                    "Expected simulated storage failure"
                )

            check(
                mocked.call_count == 1,
                "Baseline insertion attempted",
            )

        with get_connection() as connection:

            repositories = connection.execute(
                "SELECT COUNT(*) FROM repositories"
            ).fetchone()[0]

            baselines = connection.execute(
                "SELECT COUNT(*) FROM baselines"
            ).fetchone()[0]

            project = connection.execute(
                "SELECT status FROM projects WHERE id = ?",
                (project_id,),
            ).fetchone()

            logs = connection.execute(
                "SELECT COUNT(*) FROM activity_logs"
            ).fetchone()[0]

        check(
            repositories == 0,
            "Repository database insertion rolled back",
        )

        check(
            baselines == 0,
            "Baseline database insertion rolled back",
        )

        check(
            project["status"] == "created",
            "Original project status preserved",
        )

        check(
            logs == 0,
            "No misleading activity records created",
        )

        check(
            set(storage.iterdir()) == before,
            "Incomplete managed workspace removed",
        )

        check(
            (source / "main.py").read_bytes() == original,
            "Original source file preserved",
        )

        check(
            not (source / ".git").exists(),
            "Original source Git state preserved",
        )

print("\n===== BASELINE FAILURE RECOVERY TEST SUMMARY =====")
print(f"Passed: {passed}/9")
print(f"Failed: {9 - passed}")
