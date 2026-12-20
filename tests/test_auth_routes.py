import pytest
from fastapi.testclient import TestClient

from orqa.daemon.app import build_app
from orqa.daemon.auth import AuthState, TokenScope, new_secret
from orqa.proc.tmux import Tmux
from orqa.store.store import Store


@pytest.fixture
def client(tmp_path):
    auth = AuthState(new_secret(), browser_epoch=0)
    app = build_app(
        store=Store(db_path=tmp_path / "t.db"),
        tmux=Tmux(),
        version="0.0.1",
        port=7421,
        started_at=0.0,
        auth=auth,
    )
    return TestClient(app)


def _cli_headers(client) -> dict:
    return {"Authorization": f"Bearer {client.app.state.auth.mint(TokenScope.CLI)}"}


def test_login_returns_code_for_valid_cli_token(client):
    response = client.post("/api/auth/login",
headers=_cli_headers(client))
    assert response.status_code == 200
    body = response.json()
    assert len(body["code"]) == 32
    assert body["expiresInMs"] == 300000


def test_login_rejects_missing_token(client):
    assert client.post("/api/auth/login").status_code == 401


def test_login_rejects_garbage_token(client):
    response = client.post("/api/auth/login",
headers={"Authorization": "Bearer nonsense"})
    assert response.status_code == 401


def test_login_rejects_browser_token(client):
    auth = client.app.state.auth
    browser_token = auth.mint(TokenScope.BROWSER)
    response = client.post( "/api/auth/login", 
                        headers={"Authorization": f"Bearer {browser_token}"} 
                        )
    assert response.status_code == 401


def test_login_rejects_token_from_another_secret(client):
    stranger = AuthState(new_secret(), browser_epoch=0)
    token = stranger.mint(TokenScope.CLI)
    response = client.post("/api/auth/login", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401


def test_browser_route_redeems_code_for_browser_token(client):
    code = client.post("/api/auth/login", headers=_cli_headers(client)).json()["code"]
    response = client.post("/api/auth/browser", json={"code": code})
    assert response.status_code == 200
    result = client.app.state.auth.verify(response.json()["token"])
    assert result.ok is True
    assert result.payload["scope"] == "browser"
    assert result.payload["epoch"] == 0


def test_code_is_single_use(client):
    code = client.post("/api/auth/login", headers=_cli_headers(client)).json()["code"]
    first = client.post("/api/auth/browser", json={"code": code})
    second = client.post("/api/auth/browser", json={"code": code})
    assert first.status_code == 200
    assert second.status_code == 401


def test_unknown_code_is_refused(client):
    response = client.post("/api/auth/browser", json={"code": "f" * 32})
    assert response.status_code == 401


def test_expired_code_is_refused(client, monkeypatch):
    code = client.post("/api/auth/login", headers=_cli_headers(client)).json()["code"]
    monkeypatch.setattr("orqa.daemon.routes.auth.now_ms", lambda: 999999999999999)
    response = client.post("/api/auth/browser", json={"code": code})
    assert response.status_code == 401


def test_browser_route_rejects_non_string_code(client):
    response = client.post("/api/auth/browser", json={"code": [1, 2, 3]})
    assert response.status_code == 401


def test_login_without_auth_state_is_503(tmp_path):
    app = build_app(
        store=Store(db_path=tmp_path / "t2.db"),
        tmux=Tmux(),
        version="0.0.1",
        port=7421,
        started_at=0.0,
    )
    assert TestClient(app).post("/api/auth/login").status_code == 503