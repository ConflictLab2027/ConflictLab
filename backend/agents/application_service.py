
"""Controlled application of explicitly approved agent proposals."""

import shutil

from backend.logger import logger

from backend.services.agent_commit_service import COMMIT_LOCK

from backend.agents.edit_preflight import (
    preflight_generation_result,
)

from backend.agents.edit_staging import (
    prepare_application_files,
    verify_application_storage,
)

from backend.agents.edit_mutation import (
    apply_prepared_edits,
    verify_staging_identity,
    verify_original_edit,
    verify_applied_edit,
)

from backend.agents.application_database import (
    get_application,
    begin_application,
    finish_application,
    list_interrupted_applications,
    mark_recovery_required,
)

from backend.agents.recovery_discovery import discover_recovery_evidence
from backend.agents.recovery_guard import (
    get_emergency_blocks,
    RecoveryGuardError,
    ensure_mutations_allowed,
    register_emergency_block,
)


class ApplicationServiceError(ValueError):
    """An approved application could not be completed."""


class ApplicationRecoveryRequired(ApplicationServiceError):
    """Application state requires manual investigation."""


def verify_active_application(task_id, prepared):
    """Only our own staging directory and applying record may be present."""
    path = prepared["recovery_path"]
    verify_application_storage(path, prepared["recovery_identity"])
    verify_staging_identity(prepared)
    evidence = discover_recovery_evidence()
    interrupted = list_interrupted_applications()
    if (
        get_emergency_blocks()
        or len(evidence) != 1
        or evidence[0]["kind"] != "directory"
        or evidence[0]["recovery_type"] != "application"
        or evidence[0]["path"] != str(path)
        or len(interrupted) != 1
        or not interrupted[0]
        or interrupted[0]["task_id"] != task_id
        or interrupted[0]["status"] != "applying"
        or interrupted[0]["recovery_path"] != str(path)
        or interrupted[0]["edit_count"] != prepared["edit_count"]
    ):
        raise ApplicationServiceError("Application recovery evidence changed.")


def cleanup_recovery_directory(prepared):

    try:
        verify_application_storage(
            prepared["recovery_path"], prepared["recovery_identity"]
        )
        verify_staging_identity(prepared)
        shutil.rmtree(prepared["recovery_path"])

    except (OSError, ValueError):
        logger.exception(
            "Application recovery directory cleanup failed: %s",
            prepared["recovery_path"],
        )
        return False

    return True


def record_recovery_required(task_id, prepared, error):
    """Retain recovery evidence and persist exceptional failure."""

    recovery_path = str(prepared["recovery_path"])

    message = (
        "Application requires manual recovery. "
        f"{error} Recovery directory: {recovery_path}"
    )

    try:

        record = get_application(task_id)

        if record is None:
            raise ApplicationServiceError(
                "Application recovery record missing."
            )

        if record["recovery_path"] != recovery_path:
            raise ApplicationServiceError(
                "Recovery directory identity mismatch."
            )

        updated = mark_recovery_required(
            task_id,
            message,
        )

        if (
            updated is None
            or updated["status"] != "recovery_required"
        ):
            raise ApplicationServiceError(
                "Recovery state could not be verified."
            )

    except Exception:

        register_emergency_block(
            task_id,
            recovery_path,
        )

        logger.exception(
            "Could not persist recovery state for task %s",
            task_id,
        )

    logger.error(
        "Recovery required for task %s. Recovery directory: %s",
        task_id,
        recovery_path,
    )

    raise ApplicationRecoveryRequired(message)




def reconcile_applied_outcome(task_id, prepared, error):
    """Resolve an uncertain database finalization outcome."""

    try:

        record = get_application(task_id)

        if (
            record is not None
            and record["status"] == "applied"
            and record["recovery_path"]
                == str(prepared["recovery_path"])
            and record["edit_count"]
                == prepared["edit_count"]
        ):

            for edit in prepared["edits"]:

                verify_applied_edit(
                    prepared["root"],
                    edit,
                )

            logger.warning(
                "Recovered committed application outcome: %s",
                task_id,
            )

            return record

    except Exception:

        logger.exception(
            "Application outcome reconciliation failed: %s",
            task_id,
        )

    record_recovery_required(
        task_id,
        prepared,
        error,
    )


def apply_generation_result(
    task_id,
    workspace_id,
    agent_name,
    confirmed=False,
):

    if confirmed is not True:
        raise ApplicationServiceError(
            "Explicit application confirmation required."
        )

    with COMMIT_LOCK:

        try:
            ensure_mutations_allowed()

        except RecoveryGuardError as error:
            raise ApplicationServiceError(
                str(error)
            ) from error

        if get_application(task_id) is not None:
            raise ApplicationServiceError(
                "An application attempt already exists."
            )

        if list_interrupted_applications():
            raise ApplicationServiceError(
                "Unresolved application recovery state exists."
            )

        plan = preflight_generation_result(
            task_id,
            workspace_id,
            agent_name,
        )

        prepared = prepare_application_files(plan)

        # Register the attempt before modifying workspace files.

        try:

            begin_application(
                plan,
                str(prepared["recovery_path"]),
            )

        except Exception as error:

            # Registration may have committed before a
            # subsequent database read failed.

            try:
                existing = get_application(task_id)
            except Exception:
                raise ApplicationRecoveryRequired(
                    "Application registration state is uncertain. "
                    "Recovery directory retained: "
                    + str(prepared["recovery_path"])
                ) from error

            if existing is not None:

                if existing["recovery_path"] == str(
                    prepared["recovery_path"]
                ):
                    record_recovery_required(
                        task_id, prepared, error
                    )

            cleanup_recovery_directory(prepared)

            raise

        try:

            verify_active_application(task_id, prepared)
            result = apply_prepared_edits(prepared)

        except Exception as error:

            # Verify the original state independently before
            # recording a successful rollback.

            try:

                verify_staging_identity(prepared)
                for edit in prepared["edits"]:

                    verify_original_edit(
                        prepared["root"],
                        edit,
                    )

            except Exception:

                record_recovery_required(
                    task_id,
                    prepared,
                    error,
                )

            try:

                finish_application(
                    task_id,
                    "rolled_back",
                    str(error) or "Application failed.",
                )

            except Exception as database_error:

                record_recovery_required(
                    task_id,
                    prepared,
                    database_error,
                )

            cleanup_recovery_directory(prepared)

            raise ApplicationServiceError(
                "Application failed. Original file contents verified."
            ) from error

        try:
            verify_active_application(task_id, prepared)
        except Exception as error:
            record_recovery_required(task_id, prepared, error)

        # File changes succeeded. Persist the outcome before
        # removing recovery information.

        try:

            record = finish_application(
                task_id,
                "applied",
            )

        except Exception as error:

            # A database commit may have succeeded before
            # the subsequent response or read failed.

            record = reconcile_applied_outcome(
                task_id,
                prepared,
                error,
            )

        cleanup_complete = cleanup_recovery_directory(
            prepared
        )

        logger.info(
            "Agent edits applied: task=%s agent=%s files=%s",
            task_id,
            agent_name,
            result["edit_count"],
        )

        return {
            "task_id": task_id,
            "workspace_id": workspace_id,
            "agent_name": agent_name,
            "project_id": plan["project_id"],
            "status": record["status"],
            "edit_count": result["edit_count"],
            "applied_paths": result["applied_paths"],
            "operation_counts": plan["operation_counts"],
            "manifest": record["manifest"],
            "finished_at": record["finished_at"],
            "recovery_cleanup_complete": cleanup_complete,
            "edits_applied": True,
            "code_executed": False,
            "commit_created": False,
        }
