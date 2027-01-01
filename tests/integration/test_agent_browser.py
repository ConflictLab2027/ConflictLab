"""Browser acceptance against a private, short-lived local fixture server."""

import os

import pytest


@pytest.mark.skipif(os.getenv("CONFLICTLAB_BROWSER_TEST") != "1", reason="opt-in Edge test")
@pytest.mark.parametrize("mode", ["fixture", pytest.param("live", marks=pytest.mark.skipif(
    os.getenv("CONFLICTLAB_LIVE_TEST") != "1", reason="opt-in live inference"))])
def test_dashboard(lab, monkeypatch, mode):
    from browser_runner import run_browser
    from backend.database import get_connection
    from test_application_api import fixture_task

    from backend.config import settings
    monkeypatch.setattr(settings, "ollama_url", "http://127.0.0.1:11434")
    monkeypatch.setattr(settings, "model_name", "qwen2.5-coder:3b")
    if mode == "fixture":
        for workspace in (lab.a, lab.b):
            fixture_task(workspace)
    run_browser("agent_browser.cjs", mode)
    for directory, value in ((lab.path_a, 12), (lab.path_b, 27)):
        if mode == "live":
            assert (directory / "sample.py").read_text().strip() == f"value = {value}"
            assert not (directory / "extra.py").exists()
            continue
        assert (directory / "sample.py").read_bytes() == b"value = 7\n"
        assert (directory / "extra.py").read_bytes() == b"extra = 3\n"
    assert (lab.source / "sample.py").read_bytes() == b"value = 1\n"
    with get_connection() as con:
        assert con.execute("SELECT COUNT(*) FROM activity_logs WHERE action = "
                           "'AGENT_EDIT_APPLICATION'").fetchone()[0] == 2
        assert con.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert not con.execute("PRAGMA foreign_key_check").fetchall()
