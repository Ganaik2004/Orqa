import time

from fastapi.testclient import TestClient

from orqa.daemon.app import build_app
from orqa.proc.tmux import Tmux
from orqa.store.store import Store


def _client(tmp_path, monkeypatch):
    monkeypatch.setenv("ORQA_HOME", str(tmp_path / "data"))
    store = Store(db_path=tmp_path / "t.db")
    app = build_app(store=store, tmux=Tmux(), version="0.0.1", port=7421, started_at=time.monotonic())
    return TestClient(app)


def test_onboarding_round_trip(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    assert client.get("/api/config/onboarding").json() == {"done": False}
    assert client.post("/api/config/onboarding").json() == {"done": True}
    assert client.get("/api/config/onboarding").json() == {"done": True}