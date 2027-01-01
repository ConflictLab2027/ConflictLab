"""Real Windows filesystem boundaries and interrupted application recovery."""

import ctypes
import os
from pathlib import Path
import subprocess
import sys

import pytest

from test_application_api import apply, fixture_task


@pytest.mark.parametrize("swap", ["workspace", "source", "backup", "staging"])
def test_same_content_replacement(lab, monkeypatch, swap):
    from backend.agents import application_service as service
    original = service.begin_application
    url = fixture_task(lab.a)
    source = lab.path_a / "sample.py"

    def replace(plan, recovery_path):
        record = original(plan, recovery_path)
        if swap == "source":
            source.rename(source.with_suffix(".saved"))
            source.write_bytes(b"value = 1\n")
        else:
            folder = {
                "workspace": lab.path_a, "backup": Path(recovery_path) / "backup",
                "staging": Path(recovery_path) / "staged",
            }[swap]
            assert folder.resolve().is_relative_to(lab.root)
            folder.rename(folder.with_name(folder.name + "_saved"))
            folder.mkdir()
            if swap == "workspace":
                source.write_bytes(b"value = 1\n")
            else:
                (folder / "sentinel").touch()
        return record

    monkeypatch.setattr(service, "begin_application", replace)
    assert apply(lab, url, lab.a).status_code == 409
    assert source.read_bytes() == b"value = 1\n"
    assert not (lab.path_a / "extra.py").exists()
    if swap in ("backup", "staging"):
        assert list(lab.path_a.parent.glob("conflictlab_apply_*/*/sentinel"))
    assert (lab.path_b / source.name).read_bytes() == b"value = 1\n"


@pytest.mark.skipif(os.name != "nt", reason="Windows NTFS")
def test_junction_between_agents(lab):
    import _winapi
    link = lab.path_a / "other"
    url = fixture_task(lab.a, [
        {"operation": "create", "path": "other/new.py", "content": "value = 4\n"}
    ])
    _winapi.CreateJunction(str(lab.path_b), str(link))
    try:
        assert link.is_junction()
        assert apply(lab, url, lab.a).status_code == 409
        assert not (lab.path_b / "new.py").exists()
    finally:
        link.rmdir()


@pytest.mark.skipif(os.name != "nt", reason="Windows NTFS")
def test_real_short_alias(lab):
    from backend.agents.edit_paths import resolve_edit_target
    target = lab.path_a / "LongSampleFileNameForAgentAlias.py"
    target.write_bytes(b"example = 1\n")
    name = ctypes.create_unicode_buffer(32768)
    size = ctypes.windll.kernel32.GetShortPathNameW(str(target), name, len(name))
    assert 0 < size < len(name)
    alias = Path(name.value).name
    if alias == target.name:
        pytest.skip("8.3 aliases not enabled on temporary volume")
    with pytest.raises(ValueError):
        resolve_edit_target(lab.path_a, alias, "modify")


def test_interrupted_application_survives_process_exit(lab):
    from backend.agents.application_database import get_application
    from backend.agents.recovery_guard import ensure_mutations_allowed, RecoveryGuardError
    from backend.database import DATABASE_PATH, get_connection
    url = fixture_task(lab.a)
    task_id = url.rsplit("/", 1)[1]
    assert DATABASE_PATH.parent == lab.root.parent
    env = dict(os.environ, CONFLICTLAB_DATABASE_PATH=str(DATABASE_PATH),
               CONFLICTLAB_WORKSPACES_DIR=str(lab.root),
               CONFLICTLAB_LOG_FILE=str(lab.root.parent / "child.log"))
    # Exit only this test child after the first real filesystem operation.
    child = """
import os, sys
from pathlib import Path
from backend.config import settings
assert settings.workspaces_dir == Path(sys.argv[1])
assert settings.database_path == Path(sys.argv[2])
from backend.agents import edit_mutation
from backend.agents.application_service import apply_generation_result
original = edit_mutation.apply_single_edit
def interrupt(root, edit):
    original(root, edit)
    os._exit(73)
edit_mutation.apply_single_edit = interrupt
apply_generation_result(sys.argv[3], sys.argv[4], "agent_a", confirmed=True)
"""
    proc = subprocess.run([sys.executable, "-B", "-c", child, str(lab.root),
                           str(DATABASE_PATH), task_id, lab.a["id"]],
                          cwd=Path(__file__).resolve().parents[2], env=env, timeout=25)
    assert proc.returncode == 73
    record = get_application(task_id)
    assert record["status"] == "applying"
    backup = Path(record["recovery_path"])
    assert backup.parent == lab.path_a.parent
    assert (backup / "manifest.json").is_file()
    assert (backup / "backup/0").read_bytes() == b"value = 1\n"
    assert (lab.path_a / "sample.py").read_bytes() == b"value = 7\n"
    assert not (lab.path_a / "extra.py").exists()
    with pytest.raises(RecoveryGuardError):
        ensure_mutations_allowed()
    assert apply(lab, fixture_task(lab.b), lab.b).status_code == 409
    assert lab.client.post("/api/workspaces/project/1/reset?agent=agent_b",
                           json={"confirmed": True}).status_code == 409
    assert (lab.path_b / "sample.py").read_bytes() == b"value = 1\n"
    with get_connection() as con:
        assert con.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert not con.execute("PRAGMA foreign_key_check").fetchall()
