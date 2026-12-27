import time

from fastapi.testclient import TestClient

from orqa.daemon.app import build_app
from orqa.proc.tmux import Tmux
from orqa.store.store import Store


def _client(tmp_path):
    store = Store(db_path=tmp_path / "t.db")
    app = build_app(store=store, tmux=Tmux(), version="0.0.1", port=7421, started_at=time.monotonic())
    return TestClient(app)


def test_doctor_report_shape(tmp_path):
    response = _client(tmp_path).get("/api/doctor")
    assert response.status_code == 200
    body = response.json()
    assert "hostname" in body
    assert "hostOs" in body
    names = [c["name"] for c in body["checks"]]
    assert names == ["git", "tmux", "python", "command-code"]
    for check in body["checks"]:
        assert check["status"] in {"ok", "error", "timeout"}