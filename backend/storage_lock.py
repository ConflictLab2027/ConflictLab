"""Cooperative single-process ownership for startup recovery and offline backups."""
from contextlib import contextmanager
import os
from pathlib import Path

from backend.services.repository_service import is_link


def checked(path):
    path = Path(path)
    if not path.is_absolute() or ".." in path.parts or str(path).startswith("\\\\"):
        raise ValueError("Use an absolute local path.")
    for part in (path, *path.parents):
        if os.path.lexists(part) and (is_link(part) or (part.is_file() and part.stat().st_nlink != 1)):
            raise ValueError("Linked storage is not supported.")
    return path


@contextmanager
def exclusive(database):
    path = checked(database)
    path.parent.mkdir(parents=True, exist_ok=True)
    lock = checked(path.with_name(path.name+".lock"))
    with lock.open("a+b") as stream:
        stream.seek(0)
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise RuntimeError("Storage is in use. Stop the other backend or backup first.") from exc
        # The OS releases the lock on close, including after an interrupted process.
        yield
