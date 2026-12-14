import socket

import pytest

from orqa.daemon.port import (
    DEFAULT_PORT,
    NoFreePortError,
    find_free_port,
    pick_port,
    port_is_free,
)


@pytest.fixture(autouse=True)
def _no_env_port(monkeypatch):
    monkeypatch.delenv("ORQA_PORT", raising=False)


def _free_port() -> int:
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    return port


def _hold(port: int) -> socket.socket:
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.bind(("127.0.0.1", port))
    sock.listen(1)
    return sock


def test_port_is_free_returns_false_when_taken():
    port = _free_port()
    held = _hold(port)
    assert port_is_free(port) is False
    held.close()


def test_port_is_free_returns_true_when_free():
    assert port_is_free(_free_port()) is True


def test_find_free_port_returns_start_when_free():
    start = _free_port()
    assert find_free_port(start) == start


def test_find_free_port_skips_taken_ports():
    start = _free_port()
    held = _hold(start)
    assert find_free_port(start) == start + 1
    held.close()


def test_find_free_port_raises_when_range_exhausted(monkeypatch):
    monkeypatch.setattr("orqa.daemon.port.port_is_free", lambda port: False)
    with pytest.raises(NoFreePortError):
        find_free_port()


def test_pick_port_uses_env_override(monkeypatch):
    monkeypatch.setenv("ORQA_PORT", "9000")
    assert pick_port() == 9000


def test_pick_port_does_not_check_forced_port(monkeypatch):
    port = _free_port()
    held = _hold(port)
    monkeypatch.setenv("ORQA_PORT", str(port))
    assert pick_port() == port
    held.close()


def test_pick_port_ignores_invalid_env(monkeypatch):
    monkeypatch.setenv("ORQA_PORT", "not-a-number")
    assert pick_port() == find_free_port(DEFAULT_PORT)
    monkeypatch.setenv("ORQA_PORT", "0")
    assert pick_port() == find_free_port(DEFAULT_PORT)


def test_pick_port_defaults_to_free_search():
    assert pick_port() == find_free_port(DEFAULT_PORT)