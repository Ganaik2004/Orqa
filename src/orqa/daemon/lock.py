import os
from pathlib import Path
from typing import BinaryIO

from orqa.store.store import data_home


class DaemonAlreadyRunningError(Exception):
    """Another live daemon already holds the lock."""


def lock_path() -> Path:
    return data_home() / ".daemon.lock"


def acquire_lock() -> BinaryIO:
    path = lock_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    file = open(path, "a+b")
    try:
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(file.fileno(), msvcrt.LK_NBLCK, 1)  # type: ignore[attr-defined]
        else:
            import fcntl
            fcntl.flock(file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        file.close()
        raise DaemonAlreadyRunningError(
            "Daemon is already running. Use `orqa daemon stop` first."
        ) from None
    file.seek(0)
    file.truncate()
    file.write(str(os.getpid()).encode("utf-8"))
    file.flush()
    return file


def release_lock(file: BinaryIO) -> None:
    file.close()
