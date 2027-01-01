
"""Read-only path authorization for proposed agent edits."""

from pathlib import Path, PureWindowsPath
import os
import stat

from backend.agents.edit_parser import validate_relative_path

from backend.services.file_access_service import (
    resolve_file_path,
    is_blocked_name,
    is_link,
)


class EditPathError(ValueError):
    """An edit target violates workspace safety rules."""


def file_identity(path):
    """Pin a local filesystem object, rejecting links and missing IDs."""
    info = path.stat(follow_symlinks=False)
    if not info.st_ino or is_link(path):
        raise EditPathError("Unverifiable file identity.")
    return info.st_dev, info.st_ino


def parent_identity(root, target):
    """Remember every directory from the workspace to the selected file."""
    current = Path(root)
    identities = [file_identity(current)]
    for part in target.parent.relative_to(current).parts:
        current = current / part
        identities.append(file_identity(current))
    return tuple(identities)


def verify_edit_identity(root, edit, *, original=False):
    target = edit["target"]
    if parent_identity(root, target) != edit["parents"]:
        raise EditPathError("Workspace or target directory replaced.")
    if original and edit["operation"] != "create":
        if file_identity(target) != edit["source_identity"]:
            raise EditPathError("Original file replaced after preflight.")


def resolve_edit_target(root, relative_path, operation):
    """Validate a proposed target without modifying the filesystem."""

    if operation not in {"create", "modify", "delete"}:
        raise EditPathError("Unsupported edit operation.")

    if not isinstance(relative_path, str):
        raise EditPathError("Invalid target path.")

    validate_relative_path(relative_path)

    root = Path(root)

    if not root.is_absolute() or not root.is_dir():
        raise EditPathError("Invalid workspace root.")

    if any(is_link(p) for p in (root, *root.parents)):
        raise EditPathError("Linked workspace root rejected.")

    root = root.resolve(strict=True)

    parts = relative_path.split("/")

    for part in parts:

        if PureWindowsPath(part).is_reserved():
            raise EditPathError("Reserved filename.")

        if is_blocked_name(part):
            raise EditPathError("Restricted target path.")

        if "~" in part:
            raise EditPathError(
                "Potential Windows short-name alias rejected."
            )

    if operation in {"modify", "delete"}:

        target = resolve_file_path(root, relative_path)

        if target.relative_to(root).as_posix() != relative_path:
            raise EditPathError("Noncanonical target path.")

        return target

    # Creation requires an existing, authorized parent directory.

    current = root

    for part in parts[:-1]:

        current = current / part

        if is_link(current):
            raise EditPathError("Linked parent directory rejected.")

        if not current.is_dir():
            raise EditPathError(
                "Parent directory must already exist."
            )

        resolved = current.resolve(strict=True)

        if not resolved.is_relative_to(root):
            raise EditPathError("Parent escapes workspace.")

        if resolved.relative_to(root).as_posix() != (
            current.relative_to(root).as_posix()
        ):
            raise EditPathError("Noncanonical parent directory.")

    target = current / parts[-1]

    if os.path.lexists(target):
        raise EditPathError("Create target already exists.")

    # Reject case-insensitive collisions, including on
    # filesystems that permit case-sensitive filenames.

    if any(
        entry.name.casefold() == target.name.casefold()
        for entry in current.iterdir()
    ):
        raise EditPathError("Target filename collision.")

    if not target.resolve(strict=False).is_relative_to(root):
        raise EditPathError("Target escapes workspace.")

    return target
