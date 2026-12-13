import time

from fastapi.testclient import TestClient

from orqa.daemon.app import build_app


def _client() -> TestClient:
    app = build_app(version="0.0.1", port=7421, started_at=time.monotonic())
    return TestClient(app)


def test_health_returns_ok():
    response = _client().get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["ok"] is True
    assert body["version"] == "0.0.1"
    assert body["port"] == 7421
    assert body["uptime"] >= 0


def test_unknown_path_is_404():
    assert _client().get("/nope").status_code == 404