"""Independent Git commits for isolated agent workspaces."""

import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile

from pathlib import Path
from threading import RLock

from backend.services.repository_service import is_link
from backend.services.workspace_paths import validate_agent_workspace
from backend.services.file_access_service import is_blocked_name
from backend.change_detector.workspace_scanner import scan_agent_workspace

from backend.agents.recovery_guard import (
    RecoveryGuardError,
    ensure_mutations_allowed,
)


class AgentCommitError(ValueError):
    """Independent agent commit operation failed."""


COMMIT_LOCK = RLock()


def validate_commit_message(message):

    if not isinstance(message, str):
        raise AgentCommitError("Commit message must be text.")

    message = message.strip()

    if not message or len(message) > 500:
        raise AgentCommitError(
            "Commit message must contain 1 to 500 characters."
        )

    if any(ord(char) < 32 for char in message):
        raise AgentCommitError(
            "Control characters are not allowed in commit messages."
        )

    return message


def execute_git(root, *arguments, index_path=None, input_data=None):

    git = shutil.which("git")

    if not git:
        raise AgentCommitError("Git is not installed.")

    environment = {
        key: value
        for key, value in os.environ.items()
        if not key.upper().startswith("GIT_")
    }

    environment.update({
        "GIT_TERMINAL_PROMPT": "0",
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_NO_REPLACE_OBJECTS": "1",
        "GIT_DIR": str(root / ".git"),
        "GIT_WORK_TREE": str(root),
    })

    if index_path is not None:
        environment["GIT_INDEX_FILE"] = str(index_path)

    try:

        result = subprocess.run(
            [
                git,
                "--no-replace-objects",
                "-c", "core.hooksPath=" + os.devnull,
                "-c", "core.autocrlf=false",
                "-c", "commit.gpgSign=false",
                "-C", str(root),
                *arguments,
            ],
            input=input_data,
            capture_output=True,
            timeout=60,
            check=True,
            shell=False,
            env=environment,
        )

        return result.stdout

    except subprocess.CalledProcessError as error:

        raise AgentCommitError(
            error.stderr.decode("utf-8", errors="replace").strip()
            or "Git operation failed."
        ) from error

    except subprocess.TimeoutExpired as error:

        raise AgentCommitError(
            "Git operation timed out."
        ) from error


def git_text(root, *arguments, **kwargs):

    return execute_git(
        root, *arguments, **kwargs
    ).decode("utf-8").strip()


def validate_commit_workspace(workspace):

    agent = workspace["agent_name"]

    if agent not in {"agent_a", "agent_b"}:
        raise AgentCommitError("Unsupported agent.")

    root = validate_agent_workspace(
        workspace["workspace_path"],
        workspace["repository_id"],
        agent,
    )

    metadata = root / ".git"

    if not metadata.is_dir() or is_link(metadata):
        raise AgentCommitError("Invalid Git metadata.")

    for directory, folders, files in os.walk(metadata):

        for name in folders + files:

            path = Path(directory) / name

            if is_link(path):
                raise AgentCommitError(
                    "Linked Git metadata is forbidden."
                )

            if path.is_file() and path.stat().st_nlink > 1:
                raise AgentCommitError(
                    "Shared Git metadata is forbidden."
                )

    if (metadata / "objects/info/alternates").exists():
        raise AgentCommitError("Shared Git object storage detected.")

    if (metadata / "commondir").exists():
        raise AgentCommitError("Shared Git directory detected.")

    branch = agent.replace("_", "-")

    if workspace["branch_name"] != branch:
        raise AgentCommitError("Workspace branch mismatch.")

    actual_branch = git_text(
        root, "symbolic-ref", "--short", "HEAD"
    )

    if actual_branch != branch:
        raise AgentCommitError("Unexpected active Git branch.")

    actual_root = Path(
        git_text(root, "rev-parse", "--show-toplevel")
    ).resolve()

    if actual_root != root:
        raise AgentCommitError("Git repository root mismatch.")

    if git_text(root, "remote"):
        raise AgentCommitError("Unexpected Git remote detected.")

    baseline = workspace["baseline_commit"]

    if not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", baseline):
        raise AgentCommitError("Invalid baseline commit.")

    git_text(
        root,
        "merge-base",
        "--is-ancestor",
        baseline,
        "HEAD",
    )

    return root


def snapshot_hash(snapshot):

    canonical = json.dumps(
        snapshot["files"],
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")

    return hashlib.sha256(canonical).hexdigest()


def validate_snapshot_path(root, relative):

    parts = relative.split("/")

    if any(
        not part
        or part in {".", ".."}
        or is_blocked_name(part)
        or part.casefold() == ".git"
        for part in parts
    ):
        raise AgentCommitError(
            f"Restricted commit path: {relative}"
        )

    if "\\" in relative or ":" in relative:
        raise AgentCommitError("Unsafe commit path.")

    path = root.joinpath(*parts)

    if not path.is_file():
        raise AgentCommitError("Commit source file is missing.")

    if not path.resolve().is_relative_to(root):
        raise AgentCommitError("Commit path escapes workspace.")

    if any(
        is_link(parent)
        for parent in (path, *path.parents)
    ):
        raise AgentCommitError("Linked commit path detected.")

    if path.stat().st_nlink > 1:
        raise AgentCommitError("Hard-linked commit file detected.")

    return path


def create_agent_commit(workspace, message):

    message = validate_commit_message(message)

    with COMMIT_LOCK:

        try:
            ensure_mutations_allowed()

        except RecoveryGuardError as error:
            raise AgentCommitError(
                str(error)
            ) from error

        root = validate_commit_workspace(workspace)

        branch = workspace["branch_name"]

        parent = git_text(root, "rev-parse", "HEAD")

        previous_tree = git_text(
            root, "rev-parse", parent + "^{tree}"
        )

        snapshot = scan_agent_workspace(workspace)

        manifest_hash = snapshot_hash(snapshot)

        with tempfile.TemporaryDirectory(
            prefix="conflictlab_commit_"
        ) as temporary:

            index_path = Path(temporary) / "index"

            git_text(
                root,
                "read-tree",
                "--empty",
                index_path=index_path,
            )

            for item in snapshot["files"]:

                relative = item["path"]

                path = validate_snapshot_path(root, relative)

                with path.open("rb") as source:
                    content = source.read(item["size"] + 1)

                if (
                    len(content) != item["size"]
                    or hashlib.sha256(content).hexdigest()
                    != item["sha256"]
                ):
                    raise AgentCommitError(
                        "File changed during commit creation."
                    )

                blob = git_text(
                    root,
                    "hash-object",
                    "-w",
                    "--stdin",
                    input_data=content,
                )

                git_text(
                    root,
                    "update-index",
                    "--add",
                    "--cacheinfo",
                    f"100644,{blob},{relative}",
                    index_path=index_path,
                )

            tree = git_text(
                root,
                "write-tree",
                index_path=index_path,
            )

            if tree == previous_tree:
                raise AgentCommitError(
                    "No changes to commit."
                )

            if scan_agent_workspace(workspace) != snapshot:
                raise AgentCommitError(
                    "Workspace changed during commit creation."
                )

            label = (
                "Agent A"
                if workspace["agent_name"] == "agent_a"
                else "Agent B"
            )

            email = branch + "@conflictlab.local"

            commit = git_text(
                root,
                "-c", "user.name=Conflict Lab " + label,
                "-c", "user.email=" + email,
                "commit-tree",
                tree,
                "-p", parent,
                "-m", message,
            )

            if git_text(
                root, "rev-parse", commit + "^{tree}"
            ) != tree:
                raise AgentCommitError(
                    "Created commit tree verification failed."
                )

            git_text(
                root,
                "update-ref",
                "refs/heads/" + branch,
                commit,
                parent,
            )

        return {
            "workspace_id": workspace["id"],
            "repository_id": workspace["repository_id"],
            "agent_name": workspace["agent_name"],
            "branch_name": branch,
            "commit_id": commit,
            "parent_commit": parent,
            "tree_id": tree,
            "baseline_commit": workspace["baseline_commit"],
            "manifest_hash": manifest_hash,
            "message": message,
            "file_count": snapshot["file_count"],
            "total_bytes": snapshot["total_bytes"],
            "status": "committed",
        }
