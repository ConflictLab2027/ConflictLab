
"""Controlled file mutation and rollback for staged agent edits."""

import os

from backend.agents.edit_paths import file_identity, resolve_edit_target, verify_edit_identity
from backend.agents.edit_staging import (
    sha256_bytes,
    write_verified_file,
)
from backend.services.repository_service import is_link


class EditMutationError(ValueError):
    """A controlled file mutation failed."""


class EditRecoveryError(EditMutationError):
    """Automatic rollback could not be completed."""


def verify_file_hash(path, expected_hash):

    if not path.is_file() or is_link(path):
        raise EditMutationError("Unsafe or missing file.")

    if path.stat().st_nlink != 1:
        raise EditMutationError("Shared file rejected.")

    if any(is_link(parent) for parent in path.parents):
        raise EditMutationError("Linked parent rejected.")

    with path.open("rb") as file:
        content = file.read(32001)

    if len(content) > 32000:
        raise EditMutationError("File exceeds mutation byte limit.")

    if sha256_bytes(content) != expected_hash:
        raise EditMutationError("File integrity mismatch.")

    return True


def verify_staging_identity(prepared):
    for directory, identity in (
        ("recovery_path", "recovery_identity"),
        ("backup_directory", "backup_identity"),
        ("staging_directory", "staging_identity"),
    ):
        if file_identity(prepared[directory]) != prepared[identity]:
            raise EditRecoveryError("Staging or backup storage replaced.")


def validate_prepared_edit(root, edit):
    verify_edit_identity(root, edit, original=True)

    operation = edit["operation"]

    target = resolve_edit_target(
        root, edit["path"], operation
    )

    if target != edit["target"]:
        raise EditMutationError("Resolved target changed.")

    if operation in {"modify", "delete"}:

        verify_file_hash(
            target, edit["expected_sha256"]
        )

        verify_file_hash(
            edit["backup_file"],
            edit["expected_sha256"],
        )

    if operation in {"create", "modify"}:

        verify_file_hash(
            edit["staged_file"],
            edit["new_sha256"],
        )

    return target


def verify_applied_edit(root, edit):
    verify_edit_identity(root, edit)

    operation = edit["operation"]

    if operation == "delete":

        resolve_edit_target(
            root, edit["path"], "create"
        )

    else:

        target = resolve_edit_target(
            root, edit["path"], "modify"
        )

        verify_file_hash(
            target, edit["new_sha256"]
        )

    return True


def verify_original_edit(root, edit):
    verify_edit_identity(root, edit)

    if edit["operation"] == "create":

        resolve_edit_target(
            root, edit["path"], "create"
        )

    else:

        target = resolve_edit_target(
            root, edit["path"], "modify"
        )

        verify_file_hash(
            target, edit["expected_sha256"]
        )

    return True


def apply_single_edit(root, edit):

    target = validate_prepared_edit(root, edit)

    operation = edit["operation"]

    if operation == "create":

        # On Windows, rename refuses an existing destination.
        if os.name != "nt":
            raise EditMutationError(
                "This creation mechanism requires Windows."
            )

        edit["staged_file"].rename(target)

    elif operation == "modify":

        os.replace(edit["staged_file"], target)

    elif operation == "delete":

        target.unlink()

    else:

        raise EditMutationError(
            "Unsupported mutation operation."
        )


def prepare_restoration_copy(prepared, edit):
    """Create a verified restoration copy without consuming backup."""

    backup = edit["backup_file"]
    expected_hash = edit["expected_sha256"]

    verify_file_hash(backup, expected_hash)

    recovery = prepared["recovery_path"]

    if not recovery.is_dir() or is_link(recovery):
        raise EditRecoveryError("Unsafe recovery directory.")

    if any(is_link(parent) for parent in recovery.parents):
        raise EditRecoveryError("Linked recovery parent rejected.")

    restoration = recovery / "restoration"

    restoration.mkdir(exist_ok=True)

    if not restoration.is_dir() or is_link(restoration):
        raise EditRecoveryError("Unsafe restoration directory.")

    if restoration.resolve().parent != recovery.resolve():
        raise EditRecoveryError("Restoration directory escaped recovery root.")

    destination = restoration / backup.name

    with backup.open("rb") as stream:
        content = stream.read(32001)

    if len(content) > 32000:
        raise EditRecoveryError("Backup exceeds restoration limit.")

    write_verified_file(
        destination,
        content,
        expected_hash,
    )

    verify_file_hash(destination, expected_hash)

    return destination


def rollback_edits(prepared, changed):

    root = prepared["root"]

    for edit in reversed(changed):
        verify_staging_identity(prepared)

        # Do not overwrite unexpected external modifications.
        verify_applied_edit(root, edit)

        operation = edit["operation"]

        if operation == "create":

            target = resolve_edit_target(
                root, edit["path"], "delete"
            )

            target.unlink()

        else:

            restoration = prepare_restoration_copy(
                prepared, edit
            )

            verify_applied_edit(root, edit)

            if operation == "delete":

                target = resolve_edit_target(
                    root, edit["path"], "create"
                )

                if os.name != "nt":
                    raise EditRecoveryError(
                        "Windows restoration required."
                    )

                restoration.rename(target)

            else:

                target = resolve_edit_target(
                    root, edit["path"], "modify"
                )

                os.replace(restoration, target)

        verify_original_edit(root, edit)

    return True


def apply_prepared_edits(prepared):

    if prepared.get("staging_complete") is not True:
        raise EditMutationError("Completed staging required.")

    if prepared.get("edits_applied") is not False:
        raise EditMutationError("Invalid staged application state.")

    if prepared.get("code_executed") is not False:
        raise EditMutationError("Generated code execution forbidden.")

    root = prepared["root"]
    edits = prepared["edits"]

    if not 1 <= len(edits) <= 4:
        raise EditMutationError("Invalid edit count.")

    if prepared["edit_count"] != len(edits):
        raise EditMutationError("Edit count mismatch.")

    verify_staging_identity(prepared)
    # Validate the complete batch before changing any file.

    seen = set()

    for edit in edits:

        target = validate_prepared_edit(root, edit)

        canonical = str(target).casefold()

        if canonical in seen:
            raise EditMutationError(
                "Duplicate mutation target."
            )

        seen.add(canonical)

    changed = []

    try:

        for edit in edits:

            verify_staging_identity(prepared)
            apply_single_edit(root, edit)

            # Record the successful mutation before verification.
            changed.append(edit)

            verify_applied_edit(root, edit)

        for edit in edits:
            verify_applied_edit(root, edit)

    except Exception as error:

        try:

            rollback_edits(prepared, changed)

            for edit in edits:
                verify_original_edit(root, edit)

        except Exception as recovery_error:

            raise EditRecoveryError(
                "Automatic rollback failed. Recovery data retained at: "
                + str(prepared["recovery_path"])
            ) from recovery_error

        raise EditMutationError(
            "Application failed; original file contents restored."
        ) from error

    return {
        "task_id": prepared["task_id"],
        "edit_count": len(changed),
        "applied_paths": [
            edit["path"] for edit in changed
        ],
        "edits_applied": True,
        "code_executed": False,
        "recovery_path": prepared["recovery_path"],
    }
