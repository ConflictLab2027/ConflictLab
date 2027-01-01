"""Shared recovery safeguards for workspace mutations."""

from threading import RLock, local
from contextlib import contextmanager
from pathlib import Path

from backend.agents.application_database import (
    list_interrupted_applications,
)

from backend.agents.recovery_discovery import (
    discover_recovery_evidence,
    reset_directory_identity,
)


class RecoveryGuardError(ValueError):
    """Workspace mutation blocked by unresolved recovery."""


_guard_lock = RLock()

_emergency_blocks = {}

_active_reset = local()


def register_emergency_block(task_id, recovery_path):
    """Block mutations when recovery persistence is uncertain."""

    if not isinstance(task_id, str) or not task_id.strip():
        raise RecoveryGuardError("Invalid recovery task identity.")

    if (
        not isinstance(recovery_path, str)
        or not recovery_path.strip()
    ):
        raise RecoveryGuardError("Invalid recovery directory.")

    with _guard_lock:

        existing = _emergency_blocks.get(task_id)

        if existing is not None and existing != recovery_path:
            raise RecoveryGuardError(
                "Conflicting recovery directory identity."
            )

        _emergency_blocks[task_id] = recovery_path


def get_emergency_blocks():
    """Return a defensive copy of emergency recovery records."""

    with _guard_lock:
        return dict(_emergency_blocks)


def reset_identity(recovery_path):
    """Normalize storage errors at the mutation guard boundary."""
    try:
        return reset_directory_identity(Path(recovery_path))
    except (TypeError, ValueError) as error:
        raise RecoveryGuardError("Invalid active reset directory.") from error


@contextmanager
def authorize_active_reset(recovery_path, *, expected_identity=None):
    """Temporarily authorize one active reset recovery directory."""
    if getattr(_active_reset, "authorization", None) is not None:
        raise RecoveryGuardError("Nested reset authorization is forbidden.")

    identity = reset_identity(recovery_path)
    if expected_identity is not None and identity != expected_identity:
        raise RecoveryGuardError("Active reset directory was replaced.")

    _active_reset.authorization = (Path(recovery_path), identity)
    try:
        ensure_mutations_allowed()
        yield
    finally:
        del _active_reset.authorization


def is_authorized_reset_evidence(item):
    """Recognize only the current thread's exact active reset."""
    authorization = getattr(_active_reset, "authorization", None)
    if authorization is None or not isinstance(item, dict):
        return False

    target, identity = authorization
    if (
        item.get("kind") != "directory"
        or item.get("recovery_type") != "reset"
        or item.get("agent_name") != target.parent.name
        or item.get("name") != target.name
        or item.get("path") != str(target)
    ):
        return False

    try:
        return reset_identity(target) == identity
    except RecoveryGuardError:
        return False


def ensure_mutations_allowed():
    """Reject mutations when recovery state cannot be verified."""

    with _guard_lock:

        if _emergency_blocks:
            raise RecoveryGuardError(
                "Emergency application recovery block exists."
            )

        try:
            interrupted = list_interrupted_applications()

        except Exception as error:

            raise RecoveryGuardError(
                "Application recovery state unavailable."
            ) from error

        if interrupted:
            raise RecoveryGuardError(
                "Unresolved application recovery state exists."
            )

        try:
            evidence = discover_recovery_evidence()

        except Exception as error:
            raise RecoveryGuardError(
                "Filesystem recovery state unavailable."
            ) from error

        if getattr(_active_reset, "authorization", None) is not None:
            # Missing evidence is unsafe too: the backup could have moved.
            if len(evidence) != 1 or not is_authorized_reset_evidence(evidence[0]):
                raise RecoveryGuardError("Active reset evidence changed.")
        elif evidence:
            raise RecoveryGuardError(
                "Unresolved filesystem recovery evidence exists."
            )

        return True
