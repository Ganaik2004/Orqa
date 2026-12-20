import pytest
from fastapi.testclient import TestClient

from orqa.daemon.app import build_app
from orqa.daemon.auth import AuthState, TokenScope, new_secret
from orqa.daemon.middleware import CSRF_HEADER
from orqa.proc.tmux import Tmux
from orqa.store.store import Store


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.delenv("ORQA_ALLOWED_ORIGINS", raising=False)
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


def _browser_cookie(client) -> dict:
    code = client.post("/api/auth/login", headers=_cli_headers(client)).json()["code"]
    cookie = client.post("/api/auth/browser", json={"code":
code}).cookies.get("orqa-session")
    return {"orqa-session": cookie}


def test_protected_route_without_token_is_401(client):
    assert client.get("/api/projects").status_code == 401


def test_protected_route_with_valid_cli_token(client):
    assert client.get("/api/projects", headers=_cli_headers(client)).status_code == 200


def test_protected_route_with_valid_cookie(client):
    cookies = _browser_cookie(client)
    assert client.get("/api/projects", cookies=cookies).status_code == 200


def test_protected_route_with_invalid_token_is_401(client):
    response = client.get("/api/projects", headers={"Authorization": "Bearer nonsense"})
    assert response.status_code == 401


def test_health_is_exempt(client):
    assert client.get("/health").status_code == 200


def test_logout_is_exempt_from_token(client):
    assert client.post("/api/auth/logout").status_code == 200


def test_evil_origin_is_403_even_with_valid_token(client):
    response = client.get(
        "/api/projects",
        headers={**_cli_headers(client), "Origin": "http://evil.com"},
    )
    assert response.status_code == 403


def test_evil_origin_blocks_exempt_logout(client):
    response = client.post("/api/auth/logout", headers={"Origin": "http://evil.com"})
    assert response.status_code == 403


def test_allowed_extra_origin_passes_with_token(client, monkeypatch):
    monkeypatch.setenv("ORQA_ALLOWED_ORIGINS", "http://testserver")
    response = client.get(
        "/api/projects",
        headers={**_cli_headers(client), "Origin": "http://testserver"},
    )
    assert response.status_code == 200


def test_without_auth_state_everything_passes(tmp_path):
    app = build_app(
        store=Store(db_path=tmp_path / "t2.db"),
        tmux=Tmux(),
        version="0.0.1",
        port=7421,
        started_at=0.0,
    )
    client = TestClient(app)
    assert client.get("/api/projects").status_code == 200




def test_cookie_post_without_csrf_header_is_403(client):
    cookies = _browser_cookie(client)
    response = client.post(
        "/api/projects", cookies=cookies, json={"path": "/tmp/x", "name": "x"}
    )
    assert response.status_code == 403
    assert "CSRF" in response.json()["detail"]


def test_cookie_post_with_csrf_header_passes(client, tmp_path):
    cookies = _browser_cookie(client)
    response = client.post(
        "/api/projects",
        cookies=cookies,
        headers={CSRF_HEADER: "1"},
        json={"path": str(tmp_path), "name": "csrf-demo"},
    )
    assert response.status_code == 200


def test_cookie_get_needs_no_csrf_header(client):
    cookies = _browser_cookie(client)
    assert client.get("/api/projects", cookies=cookies).status_code == 200


def test_bearer_post_needs_no_csrf_header(client, tmp_path):
    response = client.post(
        "/api/projects",
        headers=_cli_headers(client),
        json={"path": str(tmp_path), "name": "bearer-write"},
    )
    assert response.status_code == 200


def test_cross_site_write_blocked_even_with_csrf_header(client, monkeypatch):
    monkeypatch.setenv("ORQA_ALLOWED_ORIGINS", "http://testserver")
    cookies = _browser_cookie(client)
    response = client.post(
        "/api/projects",
        cookies=cookies,
        headers={
            CSRF_HEADER: "1",
            "Origin": "http://testserver",
            "Sec-Fetch-Site": "cross-site",
        },
        json={"path": "/tmp/x", "name": "x"},
    )
    assert response.status_code == 403


def test_same_site_write_blocked_even_with_csrf_header(client):
    cookies = _browser_cookie(client)
    response = client.post(
        "/api/projects",
        cookies=cookies,
        headers={CSRF_HEADER: "1", "Sec-Fetch-Site": "same-site"},
        json={"path": "/tmp/x", "name": "x"},
    )
    assert response.status_code == 403