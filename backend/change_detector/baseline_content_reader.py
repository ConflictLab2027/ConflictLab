"""Read verified file content from immutable Git baselines."""

import hashlib
import json
import re

from backend.services.git_service import validate_workspace

from backend.services.git_object_verifier import (
    run_git_binary,
)

from backend.services.repository_service import is_link

from backend.services.file_access_service import (
    is_blocked_name,
)


MAX_DIFF_FILE_SIZE = 2 * 1024 * 1024


class BaselineContentError(ValueError):
    """Raised when baseline content cannot be retrieved safely."""


def read_baseline_content(repository, baseline, relative_path):
    """Return verified raw bytes from the captured baseline."""

    if not isinstance(relative_path, str) or not relative_path:
        raise BaselineContentError("File path required.")

    if len(relative_path) > 4096:
        raise BaselineContentError("File path too long.")

    parts = relative_path.split("/")

    if (
        "\\" in relative_path
        or any(part in {"", ".", ".."} for part in parts)
        or any(is_blocked_name(part) for part in parts)
        or any(
            re.search(r'[<>:"|?*\x00-\x1f]', part)
            for part in parts
        )
    ):
        raise BaselineContentError(
            "Invalid or restricted baseline path."
        )

    canonical = json.dumps(
        baseline["files"],
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")

    if (
        hashlib.sha256(canonical).hexdigest()
        != baseline["manifest_hash"]
    ):
        raise BaselineContentError(
            "Baseline manifest integrity check failed."
        )

    matches = [
        item for item in baseline["files"]
        if item["path"] == relative_path
    ]

    if len(matches) != 1:
        raise BaselineContentError(
            "Unique baseline file entry not found."
        )

    expected = matches[0]

    if expected["size"] > MAX_DIFF_FILE_SIZE:
        raise BaselineContentError(
            "Baseline file exceeds the 2 MB diff limit."
        )

    workspace = validate_workspace(
        repository["workspace_path"]
    )

    if workspace.name != repository["id"]:
        raise BaselineContentError(
            "Repository ownership mismatch."
        )

    metadata = workspace / ".git"

    if not metadata.is_dir() or is_link(metadata):
        raise BaselineContentError(
            "Invalid Git metadata directory."
        )

    commit = baseline["commit_id"]

    if not re.fullmatch(
        r"[0-9a-f]{40}|[0-9a-f]{64}", commit
    ):
        raise BaselineContentError(
            "Invalid baseline commit identifier."
        )

    tree = run_git_binary(
        workspace,
        "--literal-pathspecs",
        "ls-tree",
        "-r",
        "-z",
        commit,
        "--",
        relative_path,
    )

    entries = [
        item for item in tree.split(b"\x00")
        if item
    ]

    if len(entries) != 1:
        raise BaselineContentError(
            "Unique Git baseline object not found."
        )

    object_metadata, filename = entries[0].split(
        b"\t", 1
    )

    mode, object_type, object_id = object_metadata.split()

    if (
        mode != b"100644"
        or object_type != b"blob"
        or filename.decode("utf-8") != relative_path
    ):
        raise BaselineContentError(
            "Unexpected baseline Git object."
        )

    object_id = object_id.decode("ascii")

    if not re.fullmatch(
        r"[0-9a-f]{40}|[0-9a-f]{64}", object_id
    ):
        raise BaselineContentError(
            "Invalid Git object identifier."
        )

    object_size = int(
        run_git_binary(
            workspace,
            "cat-file",
            "-s",
            object_id,
        ).strip()
    )

    if (
        object_size != expected["size"]
        or object_size > MAX_DIFF_FILE_SIZE
    ):
        raise BaselineContentError(
            "Baseline object size mismatch."
        )

    content = run_git_binary(
        workspace,
        "cat-file",
        "blob",
        object_id,
    )

    if len(content) != expected["size"]:
        raise BaselineContentError(
            "Baseline content size mismatch."
        )

    if (
        hashlib.sha256(content).hexdigest()
        != expected["sha256"]
    ):
        raise BaselineContentError(
            "Baseline content integrity check failed."
        )

    return content
