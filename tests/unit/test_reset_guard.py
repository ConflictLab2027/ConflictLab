"""Regression tests with real temporary storage and isolated DB responses."""

import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest


@pytest.fixture
def storage(tmp_path, monkeypatch):
    from backend.config import settings
    root = tmp_path.resolve() / "workspaces"
    for agent in ("agent_a", "agent_b"):
        (root / agent).mkdir(parents=True)
    monkeypatch.setattr(settings, "workspaces_dir", root)
    monkeypatch.setattr(settings, "log_file", tmp_path / "guard.log")
    from backend.agents import recovery_guard as guard
    monkeypatch.setattr(guard, "list_interrupted_applications", lambda: [])
    monkeypatch.setattr(guard, "_emergency_blocks", {})
    return guard, root


@pytest.mark.parametrize("agent", ["agent_a", "agent_b"])
def test_scope_and_thread_isolation(storage, agent):
    guard, root = storage
    assert guard.ensure_mutations_allowed()
    active = root / agent / "conflictlab_reset_active"
    active.mkdir()
    with pytest.raises(guard.RecoveryGuardError):
        guard.ensure_mutations_allowed()
    with guard.authorize_active_reset(active):
        assert guard.ensure_mutations_allowed()
        with pytest.raises(guard.RecoveryGuardError):
            with guard.authorize_active_reset(active):
                pytest.fail("nested authorization")
        with ThreadPoolExecutor(1) as pool:
            with pytest.raises(guard.RecoveryGuardError):
                pool.submit(guard.ensure_mutations_allowed).result(timeout=5)
    with pytest.raises(guard.RecoveryGuardError):
        guard.ensure_mutations_allowed()
    assert active.is_dir()
    active.rmdir()
    assert guard.ensure_mutations_allowed()


@pytest.mark.parametrize("location", [
    "outside/agent_a/conflictlab_reset_x",
    "workspaces/sub/agent_a/conflictlab_reset_x",
    "workspaces/agent_c/conflictlab_reset_x",
    "workspaces/agent_a/conflictlab_apply_x",
    "workspaces/agent_b/conflictlab_reset_",
    "workspaces/agent_a/conflictlab_reset_missing",
    "workspaces/agent_b/conflictlab_reset_file",
])
def test_invalid_location(storage, location):
    guard, root = storage
    path = root.parent / location
    if location.endswith("_file"):
        path.touch()
    elif not location.endswith("_missing"):
        path.mkdir(parents=True)
    with pytest.raises(guard.RecoveryGuardError):
        with guard.authorize_active_reset(path):
            pytest.fail("invalid path authorized")


@pytest.mark.parametrize("path", [None, Path("agent_a/conflictlab_reset_relative")])
def test_invalid_input(storage, path):
    guard, _ = storage
    with pytest.raises(guard.RecoveryGuardError):
        with guard.authorize_active_reset(path):
            pytest.fail("invalid input authorized")


@pytest.mark.parametrize("change", ["rename", "replace", "other", "apply", "config"])
def test_change_during_scope(storage, monkeypatch, change):
    from backend.config import settings
    guard, root = storage
    active = root / "agent_a/conflictlab_reset_active"
    active.mkdir()
    with guard.authorize_active_reset(active):
        if change in ("rename", "replace"):
            active.rename(active.with_name("retained"))
            if change == "replace":
                active.mkdir()
        elif change == "config":
            new = root.parent / "other"
            for name in ("agent_a", "agent_b"):
                (new / name).mkdir(parents=True)
            monkeypatch.setattr(settings, "workspaces_dir", new)
        elif change == "other":
            (root / "agent_b/conflictlab_reset_active").mkdir()
        else:
            (root / "agent_a/conflictlab_apply_pending").mkdir()
        with pytest.raises(guard.RecoveryGuardError):
            guard.ensure_mutations_allowed()


def test_replaced_before_entry(storage):
    guard, root = storage
    active = root / "agent_a/conflictlab_reset_active"
    active.mkdir()
    before = guard.reset_identity(active)
    active.rename(active.with_name("retained"))
    active.mkdir()
    with pytest.raises(guard.RecoveryGuardError):
        with guard.authorize_active_reset(active, expected_identity=before):
            pytest.fail("replacement authorized")


@pytest.mark.parametrize("fault", ["database", "interrupted", "discovery", "emergency"])
def test_other_blocks_and_exception_cleanup(storage, monkeypatch, fault):
    guard, root = storage
    active = root / "agent_a/conflictlab_reset_active"
    active.mkdir()

    def outage():
        raise OSError("injected outage")

    with monkeypatch.context() as patch:
        if fault == "emergency":
            guard.register_emergency_block("test", str(active))
        elif fault == "discovery":
            patch.setattr(guard, "discover_recovery_evidence", outage)
        else:
            patch.setattr(guard, "list_interrupted_applications",
                          outage if fault == "database" else lambda: [{}])
        with pytest.raises(guard.RecoveryGuardError):
            with guard.authorize_active_reset(active):
                pytest.fail("guard ignored another block")
    guard._emergency_blocks.clear()
    with pytest.raises(RuntimeError):
        with guard.authorize_active_reset(active):
            raise RuntimeError("interrupted")
    with pytest.raises(guard.RecoveryGuardError):
        guard.ensure_mutations_allowed()


@pytest.mark.skipif(os.name != "nt", reason="Windows NTFS junctions")
@pytest.mark.parametrize("level", ["agent", "reset"])
def test_actual_windows_junction(storage, level):
    guard, root = storage
    parent = root / "agent_a"
    active = parent / "conflictlab_reset_test"
    other = root.parent / "unmanaged"
    other.mkdir()
    link = active
    if level == "agent":
        parent.rmdir()
        (other / active.name).mkdir()
        link = parent
    # Create a real Windows directory junction without shell interpolation.
    import _winapi
    _winapi.CreateJunction(str(other), str(link))
    try:
        assert link.is_junction()
        with pytest.raises(guard.RecoveryGuardError):
            with guard.authorize_active_reset(active):
                pytest.fail("junction authorized")
        with pytest.raises(guard.RecoveryGuardError):
            guard.ensure_mutations_allowed()
    finally:
        link.rmdir()
    assert other.exists()
