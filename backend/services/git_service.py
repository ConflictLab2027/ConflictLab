"""Internal Git version control for Conflict Lab."""

import os
import shutil
import subprocess

from pathlib import Path

from backend.config import settings
from backend.services.repository_service import is_link


class GitServiceError(ValueError):
    """Internal Git operation failed."""


def validate_workspace(workspace_path):
    managed_root = settings.workspaces_dir / "original"

    for component in (managed_root, *managed_root.parents):
        if component.exists() or component.is_symlink():
            if is_link(component):
                raise GitServiceError(
                    "Linked original storage is prohibited."
                )

    path = Path(workspace_path)

    if not path.is_absolute() or not path.is_dir():
        raise GitServiceError("Invalid workspace directory.")

    if any(is_link(p) for p in (path, *path.parents)):
        raise GitServiceError("Linked workspace paths are not allowed.")

    path = path.resolve()
    root = (settings.workspaces_dir / "original").resolve()

    if path.parent != root:
        raise GitServiceError("Workspace is outside managed storage.")

    return path


def run_git(workspace, *arguments):

    git = shutil.which("git")

    if not git:
        raise GitServiceError("Git is not installed.")

    environment = {
        key: value for key, value in os.environ.items()
        if not key.upper().startswith("GIT_")
    }

    environment["GIT_TERMINAL_PROMPT"] = "0"
    environment["GIT_CONFIG_NOSYSTEM"] = "1"
    environment["GIT_CONFIG_GLOBAL"] = os.devnull

    try:
        result = subprocess.run(
            [
                git,
                "-c", "core.hooksPath=" + os.devnull,
                "-C", str(workspace),
                *arguments,
            ],
            capture_output=True,
            text=True,
            timeout=60,
            check=True,
            shell=False,
            env=environment,
        )

        return result.stdout.strip()

    except subprocess.CalledProcessError as error:
        raise GitServiceError(error.stderr.strip()) from error

    except subprocess.TimeoutExpired as error:
        raise GitServiceError("Git operation timed out.") from error


def initialize_git(workspace_path):

    workspace = validate_workspace(workspace_path)
    metadata = workspace / ".git"

    if metadata.exists() or metadata.is_symlink():
        raise GitServiceError("Git metadata already exists.")

    try:
        run_git(
            workspace,
            "init",
            "--template=",
            "--initial-branch=main",
        )

        run_git(
            workspace,
            "config", "--local",
            "user.name", "Conflict Lab",
        )

        run_git(
            workspace,
            "config", "--local",
            "user.email", "conflictlab@localhost",
        )

        run_git(
            workspace,
            "config", "--local",
            "core.autocrlf", "false",
        )

        actual_root = Path(
            run_git(workspace, "rev-parse", "--show-toplevel")
        ).resolve()

        if actual_root != workspace:
            raise GitServiceError("Git repository root mismatch.")

        return {
            "workspace_path": str(workspace),
            "git_initialized": True,
            "branch": "main",
        }

    except Exception:
        if metadata.is_dir() and not is_link(metadata):
            shutil.rmtree(metadata, ignore_errors=True)
        raise
