"""Restricted file access for repository workspaces."""

import re
import stat

from pathlib import Path, PureWindowsPath

from backend.services.repository_database import get_repository
from backend.services.workspace_database import get_agent_workspace
from backend.services.workspace_paths import validate_agent_workspace
from backend.services.git_service import validate_workspace
from backend.services.repository_service import is_link


class FileAccessError(ValueError):
    """Raised when repository file access is invalid."""


SUPPORTED_WORKSPACES = {"original", "agent_a", "agent_b"}

BLOCKED_NAMES = {
    ".git",
    ".env",
    ".ssh",
    ".idea",
    ".vscode",
    "__pycache__",
    "credentials.json",
    "secrets.json",
    "id_rsa",
    "id_ed25519"
}

BLOCKED_EXTENSIONS = {
    ".pem", ".key", ".pfx", ".p12"
}


def is_blocked_name(name):
    normalized = name.casefold()

    return (
        normalized in BLOCKED_NAMES
        or normalized.startswith(".env.")
        or Path(normalized).suffix in BLOCKED_EXTENSIONS
    )


def resolve_workspace(project_id, workspace_type):
    """Resolve a registered project's managed workspace."""

    if workspace_type not in SUPPORTED_WORKSPACES:
        raise FileAccessError("Unsupported workspace type.")

    repository = get_repository(project_id)

    if repository is None:
        raise FileAccessError("Project repository not found.")

    if workspace_type == "original":
        root = validate_workspace(repository["workspace_path"])

        if root.name != repository["id"]:
            raise FileAccessError("Repository ownership mismatch.")

        return root

    workspace = get_agent_workspace(
        repository["id"], workspace_type
    )

    if workspace is None:
        raise FileAccessError("Agent workspace not created.")

    return validate_agent_workspace(
        workspace["workspace_path"],
        repository["id"],
        workspace_type
    )


def resolve_file_path(root, relative_path):
    """Resolve an existing regular file within a validated root."""

    if not isinstance(relative_path, str) or not relative_path:
        raise FileAccessError("File path required.")

    if len(relative_path) > 4096:
        raise FileAccessError("File path too long.")

    if "\\" in relative_path:
        raise FileAccessError("Use forward-slash paths.")

    windows_path = PureWindowsPath(relative_path)

    if windows_path.drive or windows_path.root:
        raise FileAccessError("Absolute paths are forbidden.")

    parts = relative_path.split("/")

    for part in parts:

        if part in {"", ".", ".."}:
            raise FileAccessError("Invalid path component.")

        if part.endswith((".", " ")):
            raise FileAccessError("Invalid Windows path.")

        if re.search(r'[<>:"|?*\x00-\x1f]', part):
            raise FileAccessError("Invalid path characters.")

        if PureWindowsPath(part).is_reserved():
            raise FileAccessError("Reserved filename.")

        if is_blocked_name(part):
            raise FileAccessError("Restricted file access.")

    root = Path(root)

    if not root.is_absolute() or not root.is_dir():
        raise FileAccessError("Invalid workspace root.")

    if any(is_link(p) for p in (root, *root.parents)):
        raise FileAccessError("Linked workspace root rejected.")

    root = root.resolve()

    current = root

    for part in parts:

        current = current / part

        if not current.exists() and not current.is_symlink():
            raise FileAccessError("File not found.")

        if is_link(current):
            raise FileAccessError("Linked paths are forbidden.")

    resolved = current.resolve()

    if not resolved.is_relative_to(root):
        raise FileAccessError("File escapes workspace boundary.")

    if not stat.S_ISREG(resolved.stat().st_mode):
        raise FileAccessError("Regular file required.")

    if resolved.stat().st_nlink != 1:
        raise FileAccessError("Hard-linked files are not permitted.")

    actual_relative = resolved.relative_to(root).as_posix()

    if actual_relative.casefold() != relative_path.casefold():
        raise FileAccessError("Noncanonical file path rejected.")

    if any(is_blocked_name(part) for part in resolved.relative_to(root).parts):
        raise FileAccessError("Restricted file path.")

    return resolved
