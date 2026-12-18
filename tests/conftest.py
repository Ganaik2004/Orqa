import uuid

import pytest
from fastapi.testclient import TestClient

import orqa.cli.client as client_mod
from orqa.agents.modes import ensure_starter_modes
from orqa.daemon.app import build_app
from orqa.proc.tmux import Tmux
from orqa.store.store import Store


@pytest.fixture
def cli_daemon(tmp_path, monkeypatch):
    """Run an in-process daemon (isolated home + tmux socket) and point the CLI's HTTP door at it.

    Mirrors run_daemon(): isolated ORQA_HOME, an isolated tmux socket, starter modes
    seeded at boot. The CLI's one door (client.request) forwards into the TestClient.
    """
    monkeypatch.setenv("ORQA_HOME", str(tmp_path / "data"))
    socket = f"orqa-cli-{uuid.uuid4().hex[:8]}"
    monkeypatch.setenv("ORQA_TMUX_SOCKET", socket)
    tmux = Tmux.with_socket(socket)

    test_client = TestClient(
        build_app(
            store=Store(),
            tmux=tmux,
            version="0.0.1",
            port=7421,
            started_at=0.0,
        )
    )
    ensure_starter_modes()

    def _forward(method, path, **kwargs):
        kwargs.pop("timeout", None)  # TestClient has no real sockets; timeouts are noise
        return test_client.request(method, f"/api{path}", **kwargs)

    monkeypatch.setattr(client_mod, "_send", _forward)
    yield test_client
    tmux.kill_server()
