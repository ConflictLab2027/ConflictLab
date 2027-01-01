"""Baseline integrity utilities for Conflict Lab."""

import hashlib
import json

from pathlib import Path

from backend.services.git_service import validate_workspace
from backend.services.repository_service import is_link


class BaselineError(ValueError):
    """Baseline creation or verification failed."""


def hash_file(path: Path) -> str:

    digest = hashlib.sha256()

    with path.open("rb") as source:
        while chunk := source.read(65536):
            digest.update(chunk)

    return digest.hexdigest()


def build_manifest(workspace_path, allow_empty=False) -> dict:

    workspace = validate_workspace(workspace_path)

    files = []
    pending = [workspace]

    while pending:

        directory = pending.pop()

        for path in directory.iterdir():

            relative = path.relative_to(workspace)

            if relative.parts[0] == ".git":
                continue

            if is_link(path):
                raise BaselineError(
                    f"Linked file is not allowed: {relative}"
                )

            if path.is_dir():
                pending.append(path)

            elif path.is_file():

                files.append({
                    "path": relative.as_posix(),
                    "size": path.stat().st_size,
                    "sha256": hash_file(path),
                })

            else:
                raise BaselineError(
                    f"Unsupported file: {relative}"
                )

    files.sort(key=lambda item: item["path"])

    if not files and not allow_empty:
        raise BaselineError("Repository contains no files.")

    canonical = json.dumps(
        files,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")

    return {
        "algorithm": "SHA-256",
        "file_count": len(files),
        "total_bytes": sum(item["size"] for item in files),
        "manifest_hash": hashlib.sha256(canonical).hexdigest(),
        "files": files,
    }

def create_baseline(workspace_path) -> dict:
    """Capture the initial repository baseline."""

    from backend.services.git_service import run_git, GitServiceError

    workspace = validate_workspace(workspace_path)
    metadata = workspace / ".git"

    if not metadata.is_dir() or is_link(metadata):
        raise BaselineError("Valid Git initialization is required.")

    root = Path(
        run_git(workspace, "rev-parse", "--show-toplevel")
    ).resolve()

    if root != workspace:
        raise BaselineError("Git repository root mismatch.")

    try:
        run_git(workspace, "rev-parse", "--verify", "HEAD")
    except GitServiceError:
        pass
    else:
        raise BaselineError("Repository already contains a commit.")

    manifest = build_manifest(workspace)

    # Stage every imported file without applying content filters.
    for item in manifest["files"]:

        relative = item["path"]

        blob = run_git(
            workspace,
            "hash-object",
            "-w",
            "--no-filters",
            "--",
            relative,
        )

        run_git(
            workspace,
            "update-index",
            "--add",
            "--cacheinfo",
            f"100644,{blob},{relative}",
        )

    tree = run_git(workspace, "write-tree")

    if build_manifest(workspace) != manifest:
        raise BaselineError(
            "Repository changed during baseline creation."
        )

    commit = run_git(
        workspace,
        "commit-tree",
        tree,
        "-m",
        "Conflict Lab: Initial baseline snapshot",
    )

    run_git(
        workspace,
        "update-ref",
        "refs/heads/main",
        commit,
        "0" * len(commit),
    )

    run_git(
        workspace,
        "update-ref",
        "refs/tags/conflictlab-baseline",
        commit,
        "0" * len(commit),
    )

    return {
        **manifest,
        "commit_id": commit,
        "tree_id": tree,
        "baseline_tag": "conflictlab-baseline",
        "status": "captured",
    }

def verify_baseline(workspace_path, baseline) -> dict:
    """Verify repository integrity against a stored baseline."""

    from backend.services.git_service import run_git, GitServiceError

    workspace = validate_workspace(workspace_path)

    metadata = workspace / ".git"

    if not metadata.is_dir() or is_link(metadata):
        raise BaselineError("Invalid Git metadata.")

    current = build_manifest(workspace, allow_empty=True)

    expected_files = {
        item["path"]: item for item in baseline["files"]
    }

    current_files = {
        item["path"]: item for item in current["files"]
    }

    added = sorted(current_files.keys() - expected_files.keys())

    deleted = sorted(expected_files.keys() - current_files.keys())

    modified = sorted(
        path
        for path in expected_files.keys() & current_files.keys()
        if expected_files[path] != current_files[path]
    )

    canonical = json.dumps(
        baseline["files"],
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")

    stored_manifest_valid = (
        hashlib.sha256(canonical).hexdigest()
        == baseline["manifest_hash"]
    )

    try:
        commit_valid = (
            run_git(workspace, "rev-parse", "HEAD")
            == baseline["commit_id"]
        )

        tag_valid = (
            run_git(
                workspace,
                "rev-parse",
                "refs/tags/conflictlab-baseline",
            ) == baseline["commit_id"]
        )

        tree_valid = (
            run_git(
                workspace,
                "rev-parse",
                baseline["commit_id"] + "^{tree}",
            ) == baseline["tree_id"]
        )

    except GitServiceError:
        commit_valid = False
        tag_valid = False
        tree_valid = False

    manifest_valid = (
        current["manifest_hash"] == baseline["manifest_hash"]
    )

    from backend.services.git_object_verifier import (
        verify_committed_objects,
    )

    committed_objects_valid = verify_committed_objects(
        workspace,
        baseline,
    )

    integrity_valid = all([
        committed_objects_valid,
        manifest_valid,
        stored_manifest_valid,
        commit_valid,
        tag_valid,
        tree_valid,
    ])

    return {
        "integrity_valid": integrity_valid,
        "status": "verified" if integrity_valid else "modified",
        "manifest_valid": manifest_valid,
        "stored_manifest_valid": stored_manifest_valid,
        "commit_valid": commit_valid,
        "tag_valid": tag_valid,
        "tree_valid": tree_valid,
        "committed_objects_valid": committed_objects_valid,
        "expected_hash": baseline["manifest_hash"],
        "current_hash": current["manifest_hash"],
        "added_files": added,
        "deleted_files": deleted,
        "modified_files": modified,
    }
