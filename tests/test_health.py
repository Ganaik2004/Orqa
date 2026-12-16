import threading
import time

import httpx
import uvicorn
from fastapi.testclient import TestClient

from orqa.daemon.app import build_app
from orqa.daemon.port import find_free_port
from orqa.proc.tmux import Tmux
from orqa.store.store import Store


def _client(tmp_path) -> TestClient:
        store = Store(db_path=tmp_path / "t.db")
        app = build_app(store=store, tmux=Tmux(), version="0.0.1", port=7421, started_at=time.monotonic())
        return TestClient(app)


def test_health_returns_ok(tmp_path):
    response = _client(tmp_path).get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["ok"] is True
    assert body["version"] == "0.0.1"
    assert body["port"] == 7421
    assert body["uptime"] >= 0


def test_unknown_path_is_404(tmp_path):
    assert _client(tmp_path).get("/nope").status_code == 404

def test_daemon_serves_and_stops_cleanly(tmp_path):
    port = find_free_port()
    store = Store(db_path=tmp_path / "t.db")
    app = build_app(store=store, tmux=Tmux(), version="0.0.1", port=port, started_at=time.monotonic())
    server = uvicorn.Server(
        uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning")
    )
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()

    deadline = time.monotonic() + 5
    while not server.started:
        assert time.monotonic() < deadline, "uvicorn did not start in time"
        time.sleep(0.01)

    try:
        response = httpx.get(f"http://127.0.0.1:{port}/health", timeout=5)
        assert response.status_code == 200
        assert response.json()["port"] == port
    finally:
        server.should_exit = True
        thread.join(timeout=5)

    assert not thread.is_alive()