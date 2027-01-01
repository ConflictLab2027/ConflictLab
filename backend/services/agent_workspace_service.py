"""Independent agent workspace creation."""

import os
import shutil
import stat

from pathlib import Path
from uuid import uuid4

from backend.services.baseline_service import verify_baseline, hash_file
from backend.services.git_service import validate_workspace, run_git
from backend.services.repository_service import is_link
from backend.services.workspace_paths import get_workspace_path

from backend.services.provisioning_lock import PROVISIONING_LOCK, synchronized_provisioning

from backend.services.cleanup_authorization import (
    authorize_workspace_cleanup,
    CleanupAuthorizationError
)


class AgentWorkspaceError(ValueError):
    """Raised when agent workspace creation fails."""


@synchronized_provisioning
def cleanup_workspace(destination):
    """Remove an incomplete workspace, including read-only Git files."""

    try:
        destination = authorize_workspace_cleanup(destination)
    except CleanupAuthorizationError as error:
        raise AgentWorkspaceError(str(error)) from error

    def handle_error(function, filename, error):
        if is_link(Path(filename)):
            raise error

        if not isinstance(error, PermissionError):
            raise error

        os.chmod(filename, stat.S_IWRITE | stat.S_IREAD)
        function(filename)

    shutil.rmtree(destination, onexc=handle_error)


@synchronized_provisioning
def create_agent_workspace(repository, baseline, agent_name="agent_a"):
    """Create an independent workspace from a verified baseline."""

    if agent_name not in {"agent_a", "agent_b"}:
        raise AgentWorkspaceError("Unsupported agent.")

    agent_label = "Agent A" if agent_name == "agent_a" else "Agent B"

    repository_id = repository["id"]

    source = validate_workspace(repository["workspace_path"])

    destination = get_workspace_path(repository_id, agent_name)

    if destination.exists():
        raise AgentWorkspaceError("Agent workspace already exists.")

    verification = verify_baseline(source, baseline)

    if not verification["integrity_valid"]:
        raise AgentWorkspaceError("Original baseline integrity check failed.")

    branch_name = agent_name.replace("_", "-")

    destination.mkdir(exist_ok=False)

    try:
        # Clone Git history without shared object files.
        run_git(
            destination,
            "clone",
            "--no-local",
            "--no-hardlinks",
            "--no-checkout",
            "--no-tags",
            "--",
            str(source),
            "."
        )

        # Remove the remote connection to the original repository.
        run_git(destination, "remote", "remove", "origin")

        run_git(
            destination, "config", "--local",
            "user.name", f"Conflict Lab {agent_label}"
        )

        run_git(
            destination, "config", "--local",
            "user.email", f"{branch_name}@conflictlab.local"
        )

        run_git(
            destination, "config", "--local",
            "core.autocrlf", "false"
        )

        # Start the agent branch at the exact baseline commit.
        run_git(
            destination,
            "update-ref",
            f"refs/heads/{branch_name}",
            baseline["commit_id"]
        )

        run_git(
            destination,
            "symbolic-ref",
            "HEAD",
            f"refs/heads/{branch_name}"
        )

        run_git(
            destination,
            "read-tree",
            baseline["commit_id"]
        )

        # Copy exact file bytes without checkout transformations.
        for item in baseline["files"]:
            relative = Path(item["path"])

            if relative.is_absolute() or ".." in relative.parts:
                raise AgentWorkspaceError("Unsafe baseline file path.")

            if not relative.parts or relative.parts[0].lower() == ".git":
                raise AgentWorkspaceError("Invalid baseline file path.")

            original_file = source / relative
            agent_file = destination / relative

            if not original_file.resolve().is_relative_to(source):
                raise AgentWorkspaceError("Source path escapes repository.")

            if not agent_file.resolve().is_relative_to(destination):
                raise AgentWorkspaceError("Destination path escapes workspace.")

            if any(is_link(p) for p in (original_file, *original_file.parents)):
                raise AgentWorkspaceError("Linked source file rejected.")

            agent_file.parent.mkdir(parents=True, exist_ok=True)

            shutil.copyfile(original_file, agent_file)

            if hash_file(agent_file) != item["sha256"]:
                raise AgentWorkspaceError("Copied file integrity mismatch.")

            if os.path.samefile(original_file, agent_file):
                raise AgentWorkspaceError("Shared file detected.")

        actual_commit = run_git(destination, "rev-parse", "HEAD")

        if actual_commit != baseline["commit_id"]:
            raise AgentWorkspaceError("Agent baseline commit mismatch.")

        actual_branch = run_git(
            destination, "symbolic-ref", "--short", "HEAD"
        )

        if actual_branch != branch_name:
            raise AgentWorkspaceError("Agent branch mismatch.")

        if run_git(destination, "remote"):
            raise AgentWorkspaceError("Unexpected Git remote.")

        if (destination / ".git" / "objects" / "info" / "alternates").exists():
            raise AgentWorkspaceError("Shared Git object storage detected.")

        if not verify_baseline(source, baseline)["integrity_valid"]:
            raise AgentWorkspaceError("Original baseline was modified.")

        return {
            "id": uuid4().hex,
            "repository_id": repository_id,
            "agent_name": agent_name,
            "workspace_path": str(destination),
            "baseline_commit": baseline["commit_id"],
            "baseline_hash": baseline["manifest_hash"],
            "branch_name": branch_name,
            "status": "ready"
        }

    except Exception:
        cleanup_workspace(destination)
        raise
