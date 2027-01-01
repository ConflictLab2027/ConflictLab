"""History-preserving reset of isolated agent workspaces."""

import shutil
import tempfile

from pathlib import Path

from backend.database import get_connection
from backend.services.repository_service import is_link
from backend.services.baseline_service import verify_baseline, hash_file
from backend.services.agent_commit_service import (
    COMMIT_LOCK,
    validate_commit_workspace,
    git_text,
)
from backend.services.commit_manager import (
    get_commit_context,
    get_commit_history,
    save_independent_commit,
)
from backend.change_detector.workspace_scanner import scan_agent_workspace

from backend.agents.recovery_guard import (
    RecoveryGuardError,
    authorize_active_reset,
    reset_identity,
    ensure_mutations_allowed,
)


class WorkspaceResetError(ValueError):
    """Workspace reset operation failed."""


def verify_source_snapshot(workspace, expected):

    actual = scan_agent_workspace(workspace)

    if actual["files"] != expected:
        raise WorkspaceResetError(
            "Workspace content verification failed."
        )


def reset_agent_workspace(project_id, agent_name, confirmed=False):

    if confirmed is not True:
        raise WorkspaceResetError(
            "Explicit reset confirmation is required."
        )

    with COMMIT_LOCK:

        try:
            ensure_mutations_allowed()

        except RecoveryGuardError as error:
            raise WorkspaceResetError(
                str(error)
            ) from error

        history = get_commit_history(project_id, agent_name)

        if not history["history_consistent"]:
            raise WorkspaceResetError("Inconsistent commit history.")

        repository, baseline, workspace = get_commit_context(
            project_id, agent_name
        )

        root = validate_commit_workspace(workspace)

        source = Path(repository["workspace_path"])

        if not verify_baseline(
            source, baseline
        )["integrity_valid"]:
            raise WorkspaceResetError(
                "Original baseline verification failed."
            )

        before = scan_agent_workspace(workspace)

        if before["files"] == baseline["files"]:
            if git_text(root, "rev-parse", "HEAD^{tree}") == baseline["tree_id"]:
                return {
                    "project_id": project_id,
                    "agent_name": agent_name,
                    "status": "already_reset",
                    "commit_created": False,
                    "history_preserved": True,
                }

        original_entries = [
            path for path in root.iterdir()
            if path.name.casefold() != ".git"
        ]

        for path in original_entries:
            if is_link(path):
                raise WorkspaceResetError(
                    "Linked workspace entry detected."
                )

        temporary = Path(tempfile.mkdtemp(
            prefix="conflictlab_reset_",
            dir=root.parent,
        ))

        backup = temporary / "backup"
        staged = temporary / "baseline"

        try:
            identity = reset_identity(temporary)
        except RecoveryGuardError as error:
            raise WorkspaceResetError("Unsafe reset storage.") from error

        def verify_recovery_storage():
            try:
                if reset_identity(temporary) != identity:
                    raise WorkspaceResetError("Reset storage was replaced.")
                for directory in (backup, staged):
                    if is_link(directory) or not directory.is_dir():
                        raise WorkspaceResetError("Unsafe reset subdirectory.")
            except (OSError, RecoveryGuardError) as error:
                raise WorkspaceResetError("Reset storage unavailable.") from error

        backup.mkdir()
        staged.mkdir()

        moved = []
        installed = []
        committed = False

        try:

            # Prepare and verify the complete baseline before
            # modifying the active workspace.
            for item in baseline["files"]:

                relative = Path(item["path"])

                if (
                    relative.is_absolute()
                    or ".." in relative.parts
                    or relative.parts[0].casefold() == ".git"
                ):
                    raise WorkspaceResetError(
                        "Unsafe baseline path."
                    )

                original = source / relative
                destination = staged / relative

                if any(
                    is_link(path)
                    for path in (original, *original.parents)
                ):
                    raise WorkspaceResetError(
                        "Linked baseline file detected."
                    )

                destination.parent.mkdir(
                    parents=True, exist_ok=True
                )

                shutil.copyfile(original, destination)

                if hash_file(destination) != item["sha256"]:
                    raise WorkspaceResetError(
                        "Baseline copy verification failed."
                    )

            verify_source_snapshot(
                workspace, before["files"]
            )

            verify_recovery_storage()

            # Move existing source into recoverable backup.
            for path in original_entries:

                path.rename(backup / path.name)
                moved.append(path.name)

            # Install verified baseline files.
            for path in list(staged.iterdir()):

                path.rename(root / path.name)
                installed.append(path.name)

            verify_source_snapshot(
                workspace, baseline["files"]
            )

            verification = verify_baseline(source, baseline)

            if not verification["integrity_valid"]:
                raise WorkspaceResetError(
                    "Original baseline integrity check failed: "
                    + str(verification)
                )

            reset_commit = None

            # Keep the exception inside COMMIT_LOCK and only around Git work.
            needs_commit = git_text(
                root, "rev-parse", "HEAD^{tree}"
            ) != baseline["tree_id"]

            verify_recovery_storage()
            try:
                with authorize_active_reset(temporary, expected_identity=identity):
                    if needs_commit:
                        reset_commit = save_independent_commit(
                            project_id,
                            agent_name,
                            "Conflict Lab: Restore immutable baseline",
                        )
                        committed = True
                    else:
                        git_text(root, "read-tree", "HEAD")
            except RecoveryGuardError as error:
                raise WorkspaceResetError(str(error)) from error

            with get_connection() as connection:

                connection.execute("""
                    INSERT INTO activity_logs (
                        project_id, action, message, level
                    )
                    VALUES (?, ?, ?, ?)
                """, (
                    project_id,
                    "AGENT_WORKSPACE_RESET",
                    agent_name + " restored to baseline",
                    "INFO",
                ))

            committed = True

            result = {
                "project_id": project_id,
                "agent_name": agent_name,
                "status": "reset",
                "baseline_commit": baseline["commit_id"],
                "baseline_hash": baseline["manifest_hash"],
                "restored_file_count": baseline["file_count"],
                "commit_created": reset_commit is not None,
                "reset_commit": (
                    reset_commit["commit_id"]
                    if reset_commit else None
                ),
                "history_preserved": True,
            }

        except Exception:

            try:
                current_head = git_text(
                    root, "rev-parse", "HEAD"
                )

                if committed or current_head != history["head_commit"]:
                    raise WorkspaceResetError(
                        "Reset may have been committed. "
                        "Recovery backup retained at: "
                        + str(backup)
                    )

                verify_recovery_storage()
                for name in reversed(installed):

                    (root / name).rename(staged / name)

                for name in reversed(moved):

                    (backup / name).rename(root / name)

                verify_source_snapshot(
                    workspace, before["files"]
                )

            except Exception as recovery_error:

                raise WorkspaceResetError(
                    "Manual recovery required. Backup: "
                    + str(backup)
                ) from recovery_error

            verify_recovery_storage()
            shutil.rmtree(temporary)
            raise

        verify_recovery_storage()
        shutil.rmtree(temporary)

        return result
