"""Authorization checks for incomplete agent workspace cleanup."""

import re
from pathlib import Path

from backend.config import settings
from backend.database import get_connection
from backend.services.repository_service import is_link


class CleanupAuthorizationError(ValueError):
    """Raised when workspace cleanup cannot be safely authorized."""


def authorize_workspace_cleanup(destination):
    """Validate an unregistered managed agent workspace."""

    try:
        target = Path(destination)

        if not target.is_absolute():
            raise CleanupAuthorizationError(
                "Absolute cleanup path required."
            )

        if not re.fullmatch(r"[0-9a-f]{32}", target.name):
            raise CleanupAuthorizationError(
                "Invalid cleanup workspace identifier."
            )

        agent_name = target.parent.name

        if agent_name not in {"agent_a", "agent_b"}:
            raise CleanupAuthorizationError(
                "Invalid agent cleanup boundary."
            )

        root = Path(settings.workspaces_dir)
        expected = root / agent_name / target.name

        if target != expected:
            raise CleanupAuthorizationError(
                "Cleanup path is outside managed storage."
            )

        try:
            linked = any(
                is_link(p) for p in (target, *target.parents)
            )
        except FileNotFoundError as error:
            raise CleanupAuthorizationError(
                "Cleanup workspace directory unavailable."
            ) from error

        if linked:
            raise CleanupAuthorizationError(
                "Linked cleanup paths are forbidden."
            )

        if not target.is_dir():
            raise CleanupAuthorizationError(
                "Cleanup workspace directory unavailable."
            )

        if target.resolve() != expected or target.resolve() != target:
            raise CleanupAuthorizationError(
                "Noncanonical cleanup path rejected."
            )

        with get_connection() as connection:

            rows = connection.execute(
                """
                SELECT repository_id, agent_name, workspace_path
                FROM agent_workspaces
                """
            ).fetchall()

            for row in rows:

                if (
                    row["repository_id"] == target.name
                    and row["agent_name"] == agent_name
                ):
                    raise CleanupAuthorizationError(
                        "Registered workspace cleanup forbidden."
                    )

                if Path(row["workspace_path"]).resolve() == target:
                    raise CleanupAuthorizationError(
                        "Registered workspace path cleanup forbidden."
                    )

        return target

    except CleanupAuthorizationError:
        raise

    except Exception as error:
        raise CleanupAuthorizationError(
            "Cleanup authorization could not be verified."
        ) from error
