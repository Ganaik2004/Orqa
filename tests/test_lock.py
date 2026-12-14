import os

import pytest

from orqa.daemon.lock import (
    DaemonAlreadyRunningError,
    acquire_lock,
    lock_path,
    release_lock,
)


@pytest.fixture(autouse=True)
def _isolated_home(tmp_path, monkeypatch):
    monkeypatch.setenv("ORQA_HOME", str(tmp_path / "data"))


def test_acquire_creates_file_with_current_pid():
    file = acquire_lock()
    assert lock_path().read_text(encoding="utf-8") == str(os.getpid())
    release_lock(file)


def test_second_acquire_is_refused_while_held():
    first = acquire_lock()
    with pytest.raises(DaemonAlreadyRunningError):
        acquire_lock()
    release_lock(first)


def test_acquire_again_after_release_works():
    first = acquire_lock()
    release_lock(first)
    second = acquire_lock()
    release_lock(second)


def test_stale_lock_file_is_recovered():
    lock_path().parent.mkdir(parents=True, exist_ok=True)
    lock_path().write_text("999999", encoding="utf-8")
    file = acquire_lock()
    assert lock_path().read_text(encoding="utf-8") == str(os.getpid())
    release_lock(file)


def test_lock_file_survives_release():
    file = acquire_lock()
    release_lock(file)
    assert lock_path().exists()