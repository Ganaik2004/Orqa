import pytest
from fastapi.testclient import TestClient

import orqa.cli.client as client_mod
from orqa.agents.modes import ensure_starter_modes
from orqa.daemon.app import build_app
from orqa.store.store import Store


@pytest.fixture
def cli_daemon(tmp_path, monkeypatch):
    monkeypatch.setenv("ORQA_HOME", str(tmp_path / "data"))

    # Mimic daemon boot: seed the built-in starter modes so tests that
    # expect them (mode ls seeds) see the same state as a real daemon.
    ensure_starter_modes()

    test_client = TestClient(
        build_app(
            store=Store(),
            version="0.0.1",
            port=7421,
            started_at=0.0,
        )
    )

    def _forward(method, path, **kwargs):
        kwargs.pop("timeout", None)
        return test_client.request(method, f"/api{path}", **kwargs)

    monkeypatch.setattr(client_mod, "_send", _forward)
    yield test_client