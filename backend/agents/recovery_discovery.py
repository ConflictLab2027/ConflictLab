"""Read-only discovery of durable workspace recovery evidence."""

from pathlib import Path

from backend.config import settings
from backend.services.repository_service import is_link


RECOVERY_PREFIXES = (
    "conflictlab_apply_",
    "conflictlab_reset_",
)

AGENT_DIRECTORIES = (
    "agent_a",
    "agent_b",
)


class RecoveryDiscoveryError(ValueError):
    """Recovery storage could not be safely inspected."""


def validate_storage_directory(path):

    if not path.is_absolute():
        raise RecoveryDiscoveryError(
            "Recovery storage path must be absolute."
        )

    for component in (path, *path.parents):

        if is_link(component):
            raise RecoveryDiscoveryError(
                "Linked recovery storage path detected."
            )

    if not path.is_dir():
        raise RecoveryDiscoveryError(
            "Recovery storage directory unavailable."
        )

    return path


def reset_directory_identity(target):
    return recovery_directory_identity(target, "conflictlab_reset_")


def recovery_directory_identity(target, prefix):
    """Identify a direct recovery directory in configured agent storage."""
    try:
        root = Path(settings.workspaces_dir)
        if (
            not root.is_absolute()
            or target.parent.name not in AGENT_DIRECTORIES
            or target.parent != root / target.parent.name
            or prefix not in RECOVERY_PREFIXES
            or not target.name.startswith(prefix)
            or target.name == prefix
        ):
            raise RecoveryDiscoveryError("Invalid recovery storage location.")

        validate_storage_directory(target)
        if target.resolve(strict=True) != target:
            raise RecoveryDiscoveryError("Noncanonical recovery storage path.")

        info = target.stat(follow_symlinks=False)
        if not info.st_ino:
            raise RecoveryDiscoveryError("Recovery directory identity unavailable.")
        return info.st_dev, info.st_ino
    except (OSError, RuntimeError, TypeError, ValueError) as error:
        raise RecoveryDiscoveryError("Unsafe recovery storage directory.") from error


def discover_recovery_evidence(workspaces_root=None):
    """Discover retained recovery artifacts without modifying them."""

    root = Path(
        settings.workspaces_dir
        if workspaces_root is None
        else workspaces_root
    )

    evidence = []

    try:

        validate_storage_directory(root)

        for agent in AGENT_DIRECTORIES:

            parent = validate_storage_directory(
                root / agent
            )

            for entry in sorted(
                parent.iterdir(),
                key=lambda item: item.name.casefold(),
            ):

                name = entry.name.casefold()

                if not name.startswith(RECOVERY_PREFIXES):
                    continue

                if is_link(entry):
                    kind = "linked_entry"

                elif entry.is_dir():
                    kind = "directory"

                else:
                    kind = "unexpected_entry"

                evidence.append({
                    "agent_name": agent,
                    "name": entry.name,
                    "path": str(entry),
                    "kind": kind,
                    "recovery_type": (
                        "application"
                        if name.startswith("conflictlab_apply_")
                        else "reset"
                    ),
                })

    except OSError as error:

        raise RecoveryDiscoveryError(
            "Recovery storage inspection failed."
        ) from error

    return evidence
