import time

import pytest
from fastapi.testclient import TestClient

from orqa.daemon.app import build_app
from orqa.proc.tmux import Tmux
from orqa.store.store import Store


@pytest.fixture(autouse=True)
def _isolated_home(tmp_path, monkeypatch):
    monkeypatch.setenv("ORQA_HOME", str(tmp_path / "data"))


def _client(tmp_path):
    store = Store(db_path=tmp_path / "t.db")
    app = build_app(store=store, tmux=Tmux(), version="0.0.1", port=7421, started_at=time.monotonic())
    return TestClient(app)


def test_list_empty_then_added(tmp_path):
    client = _client(tmp_path)
    assert client.get("/api/modes").json() == []
    added = client.post(
        "/api/modes",
        json={"name": "planner", "cli": "command-code", "context": "Plan first."},
    )
    assert added.status_code == 200
    assert [m["name"] for m in client.get("/api/modes").json()] == ["planner"]


def test_add_duplicate_is_400(tmp_path):
    client = _client(tmp_path)
    client.post("/api/modes", json={"name": "planner", "cli":
"command-code", "context": "Plan first."})
    response = client.post(
        "/api/modes",
        json={"name": "planner", "cli": "command-code", "context":
"Other."},
    )
    assert response.status_code == 400


def test_add_invalid_name_is_400(tmp_path):
    response = _client(tmp_path).post(
        "/api/modes", json={"name": "", "cli": "command-code",
"context": "x"}
    )
    assert response.status_code == 400


def test_remove_known_and_unknown(tmp_path):
    client = _client(tmp_path)
    added = client.post(
        "/api/modes",
        json={"name": "planner", "cli": "command-code", "context":
"Plan first."},
    )
    mode_id = added.json()["id"]
    assert client.delete(f"/api/modes/{mode_id}").status_code == 200
    assert client.get("/api/modes").json() == []
    assert client.delete(f"/api/modes/{mode_id}").status_code == 404