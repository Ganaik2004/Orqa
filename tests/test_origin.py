import pytest

from orqa.daemon.origin import host_allowed, origin_allowed


@pytest.fixture(autouse=True)
def _no_env(monkeypatch):
    monkeypatch.delenv("ORQA_ALLOWED_ORIGINS", raising=False)


def test_same_origin_loopback_allowed():
    assert origin_allowed("http://localhost:7421", "localhost:7421") is True
    assert origin_allowed("http://127.0.0.1:7421", "127.0.0.1:7421") is True
    assert origin_allowed("http://[::1]:7421", "[::1]:7421") is True


def test_other_localhost_port_rejected():
    assert origin_allowed("http://localhost:3000", "localhost:7421") is False
    assert origin_allowed("http://127.0.0.1:9999", "127.0.0.1:7421") is False


def test_different_loopback_spelling_rejected():
    assert origin_allowed("http://localhost:7421", "127.0.0.1:7421") is False


def test_missing_host_rejected():
    assert origin_allowed("http://localhost:7421", None) is False


def test_dns_rebinding_host_rejected():
    assert origin_allowed("http://evil.example:7421", "evil.example:7421") is False


def test_lan_same_origin_allowed():
    assert origin_allowed("http://192.168.1.5:7421", "192.168.1.5:7421") is True
    assert origin_allowed("http://10.1.2.3:7421", "10.1.2.3:7421") is True


def test_lan_origin_against_loopback_host_rejected():
    assert origin_allowed("http://192.168.1.5:7421", "localhost:7421") is False


def test_extra_origins_exact_only(monkeypatch):
    monkeypatch.setenv("ORQA_ALLOWED_ORIGINS", "http://localhost:5173")
    assert origin_allowed("http://localhost:5173", "127.0.0.1:7421") is True
    assert origin_allowed("http://localhost:5174", "127.0.0.1:7421") is False


def test_extra_origins_are_cleaned(monkeypatch):
    monkeypatch.setenv("ORQA_ALLOWED_ORIGINS", " HTTP://localhost:5173/ ")
    assert origin_allowed("http://localhost:5173", "anything") is True


def test_malformed_origins_rejected():
    for origin in [
        "null",
        "localhost:7421",
        "ftp://localhost:7421",
        "http://localhost:7421/x",
        "http://a@localhost:7421",
    ]:
        assert origin_allowed(origin, "localhost:7421") is False


def test_host_allowlist_edges():
    assert host_allowed("localhost:7421") is True
    assert host_allowed("127.0.0.1:7421") is True
    assert host_allowed("10.1.2.3:7421") is True
    assert host_allowed("0.0.0.0:7421") is False
    assert host_allowed("mybox.local:7421") is False