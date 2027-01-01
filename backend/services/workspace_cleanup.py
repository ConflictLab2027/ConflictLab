"""Safe cleanup of incomplete managed repositories."""

import os
import shutil
import stat

from pathlib import Path

from backend.config import settings
from backend.services.repository_service import is_link


def remove_managed_workspace(workspace_path):

    path = Path(workspace_path)

    root = (settings.workspaces_dir / "original").resolve()

    if not path.is_absolute():
        raise ValueError("Absolute workspace path required.")

    if path.parent.resolve() != root:
        raise ValueError("Workspace is outside managed storage.")

    if any(is_link(p) for p in path.parents):
        raise ValueError("Linked parent directories are not allowed.")

    if not path.exists() and not path.is_symlink():
        return

    if is_link(path) or not path.is_dir():
        raise ValueError("Invalid managed workspace.")

    def handle_remove_error(function, filename, error):

        target = Path(filename)

        if is_link(target):
            raise error

        if not isinstance(error, PermissionError):
            raise error

        os.chmod(filename, stat.S_IWRITE | stat.S_IREAD)

        function(filename)

    shutil.rmtree(
        path,
        onexc=handle_remove_error,
    )

    if path.exists():
        raise RuntimeError("Workspace cleanup failed.")
