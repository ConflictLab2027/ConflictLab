"""Synchronization for agent workspace provisioning and cleanup."""

from threading import RLock


PROVISIONING_LOCK = RLock()


from functools import wraps


def synchronized_provisioning(function):
    """Serialize provisioning operations using the shared lock."""

    @wraps(function)
    def wrapper(*args, **kwargs):
        with PROVISIONING_LOCK:
            return function(*args, **kwargs)

    return wrapper
