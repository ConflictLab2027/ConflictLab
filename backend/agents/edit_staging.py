
"""Prepare verified backups and staged agent replacement files."""

import hashlib
import os
import shutil
import tempfile
import json

from pathlib import Path

from backend.agents.recovery_discovery import recovery_directory_identity
from backend.agents.edit_paths import resolve_edit_target, verify_edit_identity, file_identity
from backend.agents.source_verifier import MAX_SOURCE_BYTES
from backend.services.repository_service import is_link


class EditStagingError(ValueError):
    """An application could not be safely staged."""


def sha256_bytes(content):
    return hashlib.sha256(content).hexdigest()


def write_verified_file(path, content, expected_hash):

    if not isinstance(content, bytes):
        raise EditStagingError("Binary content required.")

    if sha256_bytes(content) != expected_hash:
        raise EditStagingError("Content hash mismatch.")

    with path.open("xb") as file:
        file.write(content)
        file.flush()
        os.fsync(file.fileno())

    if sha256_bytes(path.read_bytes()) != expected_hash:
        raise EditStagingError("Staged file verification failed.")


def verify_application_storage(path, identity):
    if recovery_directory_identity(path, "conflictlab_apply_") != identity:
        raise EditStagingError("Recovery directory was replaced.")


def prepare_application_files(plan):

    if plan.get("preflight_passed") is not True:
        raise EditStagingError("Successful preflight required.")

    if plan.get("edits_applied") is not False:
        raise EditStagingError("Invalid application plan state.")

    if plan.get("code_executed") is not False:
        raise EditStagingError("Generated code execution forbidden.")

    root = Path(plan["root"])

    if not root.is_absolute() or not root.is_dir():
        raise EditStagingError("Invalid workspace root.")

    if any(is_link(p) for p in (root, *root.parents)):
        raise EditStagingError("Linked workspace rejected.")

    if not 1 <= len(plan["edits"]) <= 4:
        raise EditStagingError("Invalid edit count.")

    if plan["edit_count"] != len(plan["edits"]):
        raise EditStagingError("Edit count mismatch.")

    for edit in plan["edits"]:
        verify_edit_identity(root, edit, original=True)

    temporary = Path(tempfile.mkdtemp(
        prefix="conflictlab_apply_",
        dir=root.parent,
    ))

    identity = recovery_directory_identity(temporary, "conflictlab_apply_")
    try:

        return _stage_batch(plan, root, temporary, identity)
    except Exception:

        verify_application_storage(temporary, identity)
        shutil.rmtree(temporary)

        raise


def _stage_batch(plan, root, temporary, identity):
    """Write the verified batch into a fresh, caller-owned recovery directory."""
    if file_identity(temporary) != identity or temporary.parent != root.parent:
        raise EditStagingError("Unexpected staging directory.")
    backup = temporary / "backup"
    staged = temporary / "staged"

    backup.mkdir()
    staged.mkdir()

    prepared = []
    seen = set()

    for number, edit in enumerate(plan["edits"]):

        verify_edit_identity(root, edit, original=True)
        relative = edit["path"]
        operation = edit["operation"]

        target = resolve_edit_target(
            root, relative, operation
        )

        if target != edit["target"]:
            raise EditStagingError(
                "Resolved target changed."
            )

        canonical = str(target).casefold()

        if canonical in seen:
            raise EditStagingError(
                "Duplicate staging target."
            )

        seen.add(canonical)

        backup_file = None
        staged_file = None

        if operation in {"modify", "delete"}:

            with target.open("rb") as file:
                original = file.read(MAX_SOURCE_BYTES + 1)

            if len(original) > MAX_SOURCE_BYTES:
                raise EditStagingError(
                    "Original source exceeds byte limit."
                )

            if sha256_bytes(original) != edit["expected_sha256"]:
                raise EditStagingError(
                    "Source changed after preflight."
                )

            backup_file = backup / str(number)

            write_verified_file(
                backup_file,
                original,
                edit["expected_sha256"],
            )

        if operation in {"create", "modify"}:

            staged_file = staged / str(number)

            write_verified_file(
                staged_file,
                edit["new_content"],
                edit["new_sha256"],
            )

        prepared.append({
            "path": relative,
            "operation": operation,
            "target": target,
            "parents": edit["parents"],
            "source_identity": edit["source_identity"],
            "backup_file": backup_file,
            "staged_file": staged_file,
            "expected_sha256": edit["expected_sha256"],
            "new_sha256": edit["new_sha256"],
        })

    manifest = {
        "task_id": plan["task_id"],
        "workspace_id": plan["workspace_id"],
        "agent_name": plan["agent_name"],
        "project_id": plan["project_id"],
        "workspace_root": str(root),
        "edits": [
            {
                "path": item["path"],
                "operation": item["operation"],
                "backup_file": (
                    item["backup_file"].relative_to(
                        temporary
                    ).as_posix()
                    if item["backup_file"] is not None
                    else None
                ),
                "staged_file": (
                    item["staged_file"].relative_to(
                        temporary
                    ).as_posix()
                    if item["staged_file"] is not None
                    else None
                ),
                "expected_sha256": item["expected_sha256"],
                "new_sha256": item["new_sha256"],
            }
            for item in prepared
        ],
    }

    manifest_content = json.dumps(
        manifest,
        ensure_ascii=False,
        indent=2,
    ).encode("utf-8")

    write_verified_file(
        temporary / "manifest.json",
        manifest_content,
        sha256_bytes(manifest_content),
    )

    return {
        "task_id": plan["task_id"],
        "root": root,
        "recovery_path": temporary,
        "recovery_identity": identity,
        "backup_identity": file_identity(backup),
        "staging_identity": file_identity(staged),
        "backup_directory": backup,
        "staging_directory": staged,
        "manifest_path": temporary / "manifest.json",
        "edits": prepared,
        "edit_count": len(prepared),
        "staging_complete": True,
        "edits_applied": False,
        "code_executed": False,
    }
