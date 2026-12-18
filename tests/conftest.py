import pytest
from fastapi.testclient import TestClient

import orqa.cli.client as client_mod
from orqa.daemon.app import build_app
from orqa.proc.tmux import Tmux
from orqa.store.store import Store


@pytest.fixture
def cli_daemon(tmp_path, monkeypatch):
    """Run an in-process daemon and point the CLI's HTTP door at it."""
    monkeypatch.setenv("ORQA_HOME", str(tmp_path / "data"))
    test_client = TestClient(
        build_app(
            store=Store(),
            tmux=Tmux(),
            version="0.0.1",
            port=7421,
            started_at=0.0,
        )
    )
    monkeypatch.setattr(
        client_mod,
        "request",
        lambda method, path, **kwargs: test_client.request(method, f"/api{path}", **kwargs),
    )
    return test_client