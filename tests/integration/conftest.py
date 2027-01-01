"""Opt-in, disposable Git/SQLite fixtures for the real FastAPI app."""

import os
import tempfile
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest


@pytest.fixture
def lab_source():
    return {"sample.py": b"value = 1\n"}


@pytest.fixture
def lab(monkeypatch, request, lab_source):
    if os.environ.get("CONFLICTLAB_TEMP_GIT_TESTS") != "1":
        pytest.skip("Set CONFLICTLAB_TEMP_GIT_TESTS=1 to permit temporary Git commits")

    from backend.config import settings
    from fastapi.testclient import TestClient

    with tempfile.TemporaryDirectory(prefix="conflictlab_test_") as temp:
        base = Path(temp).resolve()
        if base.parent != Path(tempfile.gettempdir()).resolve():
            pytest.fail("Test repositories must be under system temporary storage")
        root = base / "workspaces"
        db = base / "test.db"
        monkeypatch.setattr(settings, "workspaces_dir", root)
        monkeypatch.setattr(settings, "database_path", db)
        # Do not attach the production log file when importing backend modules.
        import logging
        log = logging.getLogger("conflictlab")
        monkeypatch.setattr(log, "handlers", [logging.NullHandler()])
        monkeypatch.setattr(settings, "log_file", base / "test.log")
        monkeypatch.setattr(settings, "concurrent_agents", getattr(request, "param", False))
        from backend import database
        monkeypatch.setattr(database, "DATABASE_PATH", db)
        from backend.main import app
        from backend.services import git_service, baseline_database, baseline_service
        from backend.services.workspace_manager import provision_agent_workspace
        from backend.services.workspace_database import initialize_workspace_database

        from backend.agents.task_database import initialize_task_database
        database.initialize_database()
        initialize_task_database()
        initialize_workspace_database()
        repo = uuid4().hex
        source = root / "original" / repo
        source.mkdir(parents=True)
        for filename, content in lab_source.items():
            assert Path(filename).name == filename and filename.endswith(".py")
            (source / filename).write_bytes(content)
        git_service.initialize_git(source)
        baseline = baseline_service.create_baseline(source)
        with database.get_connection() as con:
            con.execute("INSERT INTO projects (name) VALUES ('temporary')")
            con.execute("""
                INSERT INTO repositories
                    (id, project_id, name, source_type, workspace_path, file_count,
                     python_file_count, total_bytes)
                VALUES (?, 1, 'example', 'local', ?, ?, ?, ?)
            """, (repo, str(source), len(lab_source), len(lab_source), baseline["total_bytes"]))
            baseline_database.insert_baseline(con, repo, baseline)

        with TestClient(app) as client:
            a, b = [provision_agent_workspace(1, agent)
                    for agent in ("agent_a", "agent_b")]
            yield SimpleNamespace(
                client=client, baseline=baseline, source=source, root=root, a=a, b=b,
                path_a=Path(a["workspace_path"]), path_b=Path(b["workspace_path"]),
            )
