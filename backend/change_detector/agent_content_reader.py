"""Read raw file content safely from isolated agent workspaces."""

import hashlib

from backend.services.file_access_service import (
    resolve_workspace,
    resolve_file_path,
    FileAccessError,
)

from backend.change_detector.baseline_content_reader import (
    MAX_DIFF_FILE_SIZE,
)


class AgentContentError(ValueError):
    """Raised when agent file content cannot be read safely."""


def read_agent_content(
    project_id,
    agent_name,
    relative_path,
    expected_sha256=None,
):
    """Return raw bytes from a permitted agent workspace file."""

    if agent_name not in {"agent_a", "agent_b"}:
        raise AgentContentError("Unsupported agent.")

    try:

        root = resolve_workspace(
            project_id,
            agent_name,
        )

        path = resolve_file_path(
            root,
            relative_path,
        )

        before = path.stat()

        if before.st_nlink > 1:
            raise AgentContentError(
                "Hard-linked files are forbidden."
            )

        if before.st_size > MAX_DIFF_FILE_SIZE:
            raise AgentContentError(
                "Agent file exceeds the 2 MB diff limit."
            )

        with path.open("rb") as file:

            content = file.read(
                MAX_DIFF_FILE_SIZE + 1
            )

        after = path.stat()

        if len(content) > MAX_DIFF_FILE_SIZE:
            raise AgentContentError(
                "Agent file exceeds the diff limit."
            )

        if (
            before.st_size != after.st_size
            or before.st_mtime_ns != after.st_mtime_ns
            or before.st_ino != after.st_ino
            or len(content) != after.st_size
            or after.st_nlink > 1
        ):
            raise AgentContentError(
                "Agent file changed during content retrieval."
            )

        actual_sha256 = hashlib.sha256(
            content
        ).hexdigest()

        if (
            expected_sha256 is not None
            and actual_sha256 != expected_sha256
        ):
            raise AgentContentError(
                "Agent file changed since the workspace scan."
            )

        return content

    except FileAccessError as error:

        raise AgentContentError(
            str(error)
        ) from error

    except OSError as error:

        raise AgentContentError(
            "Unable to read agent file safely."
        ) from error
