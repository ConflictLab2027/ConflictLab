"""Independent verification of committed Git file contents."""

import hashlib
import os
import re
import shutil
import subprocess

from backend.services.git_service import (
    validate_workspace,
    GitServiceError,
)
from backend.services.repository_service import is_link
from backend.logger import logger


def run_git_binary(workspace, *arguments):

    git = shutil.which("git")

    if not git:
        raise GitServiceError("Git is not installed.")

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
    })

    try:

        result = subprocess.run(
            [
                git,
                "--no-replace-objects",
                "-c", "core.hooksPath=" + os.devnull,
                "-C", str(workspace),
                *arguments,
            ],
            capture_output=True,
            timeout=60,
            check=True,
            shell=False,
            env=environment,
        )

        return result.stdout

    except (
        subprocess.CalledProcessError,
        subprocess.TimeoutExpired,
        OSError,
    ) as error:

        stderr = getattr(error, "stderr", None)

        if isinstance(stderr, bytes):
            stderr = stderr.decode("utf-8", errors="replace")

        logger.exception(
            "Git object operation failed | workspace=%s | "
            "arguments=%r | returncode=%s | stderr=%r",
            workspace,
            arguments,
            getattr(error, "returncode", None),
            stderr,
        )

        raise GitServiceError(
            "Git object verification failed."
        ) from error


def verify_committed_objects(workspace_path, baseline):

    workspace = validate_workspace(workspace_path)

    metadata = workspace / ".git"

    if not metadata.is_dir() or is_link(metadata):
        return False

    commit = baseline["commit_id"]

    if not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", commit):
        return False

    expected = {
        item["path"]: item
        for item in baseline["files"]
    }

    try:

        tree = run_git_binary(
            workspace,
            "ls-tree",
            "-r",
            "-z",
            commit,
        )

        actual = {}

        for entry in tree.split(b"\x00"):

            if not entry:
                continue

            metadata, filename = entry.split(b"\t", 1)

            mode, object_type, object_id = metadata.split()

            if object_type != b"blob":
                return False

            if mode != b"100644":
                return False

            path = filename.decode("utf-8")

            if path not in expected or path in actual:
                return False

            content = run_git_binary(
                workspace,
                "cat-file",
                "blob",
                object_id.decode("ascii"),
            )

            actual[path] = {
                "path": path,
                "size": len(content),
                "sha256": hashlib.sha256(content).hexdigest(),
            }

        return actual == expected

    except (
        GitServiceError,
        ValueError,
        UnicodeError,
    ):

        return False
