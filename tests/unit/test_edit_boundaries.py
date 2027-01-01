"""Local proposal and file boundary tests with synthetic input only."""

import json
import os

import pytest


@pytest.mark.parametrize("path", [
    "../agent_b/sample.py", "/sample.py", "C:/sample.py", "a\\b.py",
    ".env", ".git/config", "private.key", "nul.py", "a.py:stream",
    "folder./file.py", "a//b.py", "a/./b.py", "a/CON.txt",
])
def test_reject_unsafe_proposal(path, tmp_path, monkeypatch):
    from backend.config import settings
    monkeypatch.setattr(settings, "log_file", tmp_path / "test.log")
    from backend.agents.edit_parser import parse_agent_response, InvalidAgentResponse
    raw = json.dumps({"summary": "fixture", "edits": [
        {"path": path, "operation": "create", "content": "value = 1"}
    ]})
    with pytest.raises(InvalidAgentResponse):
        parse_agent_response(raw)


def test_reject_shared_file_and_short_alias(tmp_path, monkeypatch):
    from backend.config import settings
    monkeypatch.setattr(settings, "log_file", tmp_path / "test.log")
    from backend.agents.edit_paths import resolve_edit_target
    root = tmp_path.resolve()
    source = root / "example.py"
    source.write_bytes(b"value = 1")
    os.link(source, root / "alias.py")
    for filename in ("alias.py", "example.py", "EXAMPL~1.PY"):
        with pytest.raises(ValueError):
            resolve_edit_target(root, filename, "modify")
    assert source.read_bytes() == b"value = 1"
