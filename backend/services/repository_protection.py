"""Read-only protection for immutable original repositories."""

import os
import stat

from pathlib import Path, PureWindowsPath

from backend.services.git_service import validate_workspace
from backend.services.repository_service import is_link
from backend.services.baseline_service import verify_baseline


class RepositoryProtectionError(ValueError):
    """Original repository protection failed."""


def get_baseline_paths(repository, baseline):

    root = validate_workspace(repository["workspace_path"])

    if root.name != repository["id"]:
        raise RepositoryProtectionError(
            "Repository ownership mismatch."
        )

    paths = []

    for item in baseline["files"]:

        relative = item["path"]
        parts = relative.split("/")
        windows_path = PureWindowsPath(relative)

        if (
            windows_path.drive
            or windows_path.root
            or "\\" in relative
            or ":" in relative
            or any(p in {"", ".", ".."} for p in parts)
            or any(p.casefold() == ".git" for p in parts)
            or any(p.endswith((".", " ")) for p in parts)
            or any(PureWindowsPath(p).is_reserved() for p in parts)
        ):
            raise RepositoryProtectionError(
                "Unsafe baseline path."
            )

        path = root.joinpath(*parts)

        if any(is_link(p) for p in (path, *path.parents)):
            raise RepositoryProtectionError(
                "Linked source path rejected."
            )

        if not path.resolve().is_relative_to(root):
            raise RepositoryProtectionError(
                "Source path escapes repository."
            )

        metadata = path.stat()

        if not stat.S_ISREG(metadata.st_mode):
            raise RepositoryProtectionError(
                "Regular source file required."
            )

        if metadata.st_nlink != 1:
            raise RepositoryProtectionError(
                "Hard-linked source file rejected."
            )

        paths.append(path)

    if not paths or len(set(paths)) != len(paths):
        raise RepositoryProtectionError(
            "Invalid baseline file list."
        )

    return root, paths


def is_read_only(path):

    metadata = path.stat()

    if os.name == "nt":
        return bool(
            metadata.st_file_attributes
            & stat.FILE_ATTRIBUTE_READONLY
        )

    return not bool(
        metadata.st_mode
        & (stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH)
    )


def get_protection_status(repository, baseline):

    root, paths = get_baseline_paths(repository, baseline)

    verification = verify_baseline(root, baseline)

    protected = [
        path for path in paths if is_read_only(path)
    ]

    writable = [
        path.relative_to(root).as_posix()
        for path in paths if not is_read_only(path)
    ]

    protection_enabled = (
        len(protected) == len(paths)
        and verification["integrity_valid"]
    )

    return {
        "repository_id": repository["id"],
        "protection_enabled": protection_enabled,
        "status": (
            "protected" if protection_enabled
            else "not_protected"
        ),
        "protection_mode": "read_only",
        "total_files": len(paths),
        "protected_files": len(protected),
        "writable_files": writable,
        "integrity_valid": verification["integrity_valid"],
        "baseline_commit": baseline["commit_id"],
        "baseline_hash": baseline["manifest_hash"],
    }


def protect_original_repository(repository, baseline):

    root, paths = get_baseline_paths(repository, baseline)

    verification = verify_baseline(root, baseline)

    if not verification["integrity_valid"]:
        raise RepositoryProtectionError(
            "Cannot protect an invalid baseline."
        )

    changed = []

    try:

        for path in paths:

            if is_read_only(path):
                continue

            original_mode = stat.S_IMODE(path.stat().st_mode)

            changed.append((path, original_mode))

            os.chmod(
                path,
                original_mode
                & ~(stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH)
            )

            if not is_read_only(path):
                raise RepositoryProtectionError(
                    "Read-only protection could not be applied."
                )

        result = get_protection_status(repository, baseline)

        if not result["protection_enabled"]:
            raise RepositoryProtectionError(
                "Repository protection verification failed."
            )

        return result

    except Exception:

        for path, original_mode in reversed(changed):
            os.chmod(path, original_mode)

        raise
