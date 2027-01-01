"""Exercise the production reset API with disposable Git repositories."""

import pytest

RESET = "/api/workspaces/project/1/reset"


def reset(lab, agent="agent_a", confirmed=True):
    return lab.client.post(RESET, params={"agent": agent}, json={"confirmed": confirmed})


def commit(lab, agent="agent_a"):
    result = lab.client.post("/api/commits/project/1", params={"agent": agent},
                             json={"message": "temporary fixture change"})
    assert result.status_code == 201, result.text
    return result.json()["commit_id"]


def test_real_nested_reset_and_isolation(lab):
    from backend.services.agent_commit_service import git_text
    from backend.services.baseline_service import verify_baseline
    from backend.services.commit_manager import get_commit_history
    from backend.agents.recovery_discovery import discover_recovery_evidence
    from backend.database import get_connection

    original = (lab.source / "sample.py").read_bytes()
    for i, (agent, directory) in enumerate([("agent_a", lab.path_a), ("agent_b", lab.path_b)]):
        (directory / "sample.py").write_bytes(b"value = 2\n")
        (directory / "extra.py").write_bytes(b"more = 3\n")
        parent = commit(lab, agent)
        result = reset(lab, agent)
        assert result.status_code == 200, result.text
        data = result.json()
        assert data["commit_created"] and data["history_preserved"]
        assert git_text(directory, "rev-parse", "HEAD^") == parent
        assert git_text(directory, "rev-parse", "HEAD^{tree}") == lab.baseline["tree_id"]
        assert git_text(directory, "status", "--porcelain") == ""
        assert (directory / "sample.py").read_bytes() == original
        assert not (directory / "extra.py").exists()
        history = get_commit_history(1, agent)
        assert history["history_consistent"] and history["commit_count"] == 2
        assert history["head_commit"] == data["reset_commit"]
        assert reset(lab, agent).json()["status"] == "already_reset"
        assert not discover_recovery_evidence()
        if i == 0:
            assert git_text(lab.path_b, "rev-parse", "HEAD") == lab.baseline["commit_id"]
        assert verify_baseline(lab.source, lab.baseline)["integrity_valid"]
    with get_connection() as con:
        assert con.execute("SELECT COUNT(*) FROM activity_logs WHERE action = "
                           "'AGENT_WORKSPACE_RESET'").fetchone()[0] == 2


def test_uncommitted_reset_requires_confirmation_and_clear_storage(lab):
    from backend.services.agent_commit_service import git_text
    path = lab.path_a / "sample.py"
    path.write_bytes(b"changed = True\n")
    assert reset(lab, confirmed=False).status_code == 409
    assert reset(lab, confirmed="true").status_code == 422
    retained = lab.path_b.parent / "conflictlab_apply_pending"
    retained.mkdir()
    assert reset(lab).status_code == 409
    assert path.read_bytes() == b"changed = True\n"
    retained.rmdir()
    result = reset(lab)
    assert result.status_code == 200, result.text
    assert not result.json()["commit_created"]
    assert git_text(lab.path_a, "rev-parse", "HEAD") == lab.baseline["commit_id"]
    assert path.read_bytes() == (lab.source / path.name).read_bytes()


def test_competing_evidence_inside_commit_rolls_back(lab, monkeypatch):
    from backend.services import workspace_reset_service as service
    from backend.agents.recovery_guard import RecoveryGuardError, ensure_mutations_allowed
    from backend.services.agent_commit_service import git_text
    path = lab.path_a / "sample.py"
    path.write_bytes(b"value = 3\n")
    head = commit(lab)
    real_save = service.save_independent_commit
    other = lab.path_b.parent / "conflictlab_reset_other"

    def competing_save(*args):
        other.mkdir()
        return real_save(*args)

    monkeypatch.setattr(service, "save_independent_commit", competing_save)
    assert reset(lab).status_code == 409
    assert git_text(lab.path_a, "rev-parse", "HEAD") == head
    assert path.read_bytes() == b"value = 3\n"
    assert not list(lab.path_a.parent.glob("conflictlab_reset_*"))
    with pytest.raises(RecoveryGuardError):
        ensure_mutations_allowed()
    other.rmdir()
    assert ensure_mutations_allowed()


def test_after_commit_error_retains_backup_and_blocks_next_reset(lab, monkeypatch):
    from backend.services import workspace_reset_service as service
    from backend.services.commit_manager import get_commit_history
    path = lab.path_a / "sample.py"
    path.write_bytes(b"value = 4\n")
    commit(lab)
    real_save = service.save_independent_commit

    def lost_response(*args):
        real_save(*args)
        raise OSError("injected lost response")

    monkeypatch.setattr(service, "save_independent_commit", lost_response)
    assert reset(lab).status_code == 409
    assert get_commit_history(1, "agent_a")["history_consistent"]
    backup, = lab.path_a.parent.glob("conflictlab_reset_*/backup/sample.py")
    assert backup.read_bytes() == b"value = 4\n"
    assert path.read_bytes() == (lab.source / path.name).read_bytes()
    assert reset(lab, "agent_b").status_code == 409


def test_persisted_metadata_survives_lost_sqlite_acknowledgement(lab, monkeypatch):
    from contextlib import contextmanager
    from backend.services import commit_manager as manager
    from backend.services.agent_commit_service import git_text
    from backend.database import get_connection
    path = lab.path_a / "sample.py"
    path.write_bytes(b"value = 8\n")
    previous = commit(lab)

    @contextmanager
    def lose_ack():
        with get_connection() as con:
            yield con
        raise OSError("injected after successful SQLite commit")

    monkeypatch.setattr(manager, "get_connection", lose_ack)
    response = reset(lab)
    assert response.status_code == 200, response.text
    assert git_text(lab.path_a, "rev-parse", "HEAD^") == previous
    assert manager.get_commit_history(1, "agent_a")["history_consistent"]
    assert not list(lab.path_a.parent.glob("conflictlab_reset_*"))
