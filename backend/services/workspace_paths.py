"""Safe path management for isolated agent workspaces."""

import re
from pathlib import Path

from backend.config import settings
from backend.services.repository_service import is_link


class WorkspacePathError(ValueError):
    """Raised when a workspace path is unsafe."""


SUPPORTED_AGENTS = {"agent_a", "agent_b"}


def get_agent_root(agent_name):
    """Return the managed storage root for an agent."""

    if agent_name not in SUPPORTED_AGENTS:
        raise WorkspacePathError("Unsupported agent.")

    root = settings.workspaces_dir / agent_name

    if any(is_link(p) for p in (root, *root.parents) if p.exists() or p.is_symlink()):
        raise WorkspacePathError("Linked workspace directories are forbidden.")

    root.mkdir(parents=True, exist_ok=True)

    return root.resolve()


def get_workspace_path(repository_id, agent_name):
    """Construct a deterministic repository-specific workspace path."""

    if not isinstance(repository_id, str):
        raise WorkspacePathError("Invalid repository identifier.")

    if not re.fullmatch(r"[0-9a-f]{32}", repository_id):
        raise WorkspacePathError("Invalid repository identifier.")

    root = get_agent_root(agent_name)
    destination = root / repository_id

    if destination.exists() or destination.is_symlink():
        if is_link(destination):
            raise WorkspacePathError("Linked workspaces are forbidden.")

        if not destination.is_dir():
            raise WorkspacePathError("Invalid workspace directory.")

    if destination.resolve().parent != root:
        raise WorkspacePathError("Workspace escapes managed storage.")

    return destination


def validate_agent_workspace(workspace_path, repository_id, agent_name):
    """Validate an existing workspace against its expected location."""

    expected = get_workspace_path(repository_id, agent_name)
    supplied = Path(workspace_path)

    if not supplied.is_absolute():
        raise WorkspacePathError("Absolute workspace path required.")

    if not supplied.is_dir():
        raise WorkspacePathError("Workspace does not exist.")

    if any(is_link(p) for p in (supplied, *supplied.parents)):
        raise WorkspacePathError("Linked workspace paths are forbidden.")

    if supplied.resolve() != expected:
        raise WorkspacePathError("Workspace ownership mismatch.")

    return expected


if __name__ == "__main__":
    repository_id = "a" * 32

    agent_a = get_workspace_path(repository_id, "agent_a")
    agent_b = get_workspace_path(repository_id, "agent_b")

    assert agent_a != agent_b
    print("[PASS] Independent agent workspace paths")

    assert agent_a.parent.name == "agent_a"
    print("[PASS] Agent A storage boundary")

    assert agent_b.parent.name == "agent_b"
    print("[PASS] Agent B storage boundary")

    assert agent_a.name == repository_id
    print("[PASS] Repository-specific workspace path")

    try:
        get_workspace_path("../original", "agent_a")
    except WorkspacePathError:
        print("[PASS] Path traversal rejected")
    else:
        raise AssertionError("Unsafe path accepted")

    try:
        get_workspace_path(repository_id, "unknown")
    except WorkspacePathError:
        print("[PASS] Unsupported agent rejected")
    else:
        raise AssertionError("Unsupported agent accepted")

    print("\nPassed: 6/6")
    print("Failed: 0")
