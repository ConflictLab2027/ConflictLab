"""Read-only scanning of isolated agent workspaces."""

import stat

from backend.services.baseline_service import hash_file
from backend.services.repository_service import is_link
from backend.services.workspace_paths import validate_agent_workspace


class WorkspaceScanError(ValueError):
    """Workspace scanning failed."""


MAX_FILES = 20000
MAX_ENTRIES = 50000
MAX_BYTES = 500 * 1024 * 1024


def scan_agent_workspace(workspace, *, include_file=None):

    root = validate_agent_workspace(
        workspace["workspace_path"],
        workspace["repository_id"],
        workspace["agent_name"],
    )

    files = []
    pending = [root]
    total_bytes = 0
    entries = 0

    while pending:

        directory = pending.pop()

        for path in directory.iterdir():

            entries += 1

            if entries > MAX_ENTRIES:
                raise WorkspaceScanError(
                    "Workspace entry limit exceeded."
                )

            relative = path.relative_to(root)

            if relative.parts[0].casefold() == ".git":
                continue

            if is_link(path):
                raise WorkspaceScanError(
                    f"Linked path detected: {relative}"
                )

            if not path.resolve().is_relative_to(root):
                raise WorkspaceScanError(
                    f"Path escapes workspace: {relative}"
                )

            metadata = path.stat()

            if stat.S_ISDIR(metadata.st_mode):
                pending.append(path)
                continue

            if not stat.S_ISREG(metadata.st_mode):
                raise WorkspaceScanError(
                    f"Unsupported file: {relative}"
                )

            if metadata.st_nlink > 1:
                raise WorkspaceScanError(
                    f"Hard-linked file detected: {relative}"
                )

            if include_file is not None and not include_file(relative.as_posix()):
                continue

            total_bytes += metadata.st_size

            if len(files) >= MAX_FILES:
                raise WorkspaceScanError(
                    "Workspace file limit exceeded."
                )

            if total_bytes > MAX_BYTES:
                raise WorkspaceScanError(
                    "Workspace size limit exceeded."
                )

            digest = hash_file(path)

            after = path.stat()

            if (
                metadata.st_size != after.st_size
                or metadata.st_mtime_ns != after.st_mtime_ns
                or metadata.st_ino != after.st_ino
            ):
                raise WorkspaceScanError(
                    f"File changed during scanning: {relative}"
                )

            files.append({
                "path": relative.as_posix(),
                "size": metadata.st_size,
                "sha256": digest,
            })

    files.sort(key=lambda item: item["path"])

    return {
        "repository_id": workspace["repository_id"],
        "agent_name": workspace["agent_name"],
        "file_count": len(files),
        "total_bytes": total_bytes,
        "files": files,
    }
