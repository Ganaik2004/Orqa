import pytest
from fastapi.testclient import TestClient

from orqa.daemon.app import build_app
from orqa.daemon.auth import AuthState, TokenScope, new_secret
from orqa.daemon.config import load_config
from orqa.daemon.routes.auth import COOKIE_NAME
from orqa.proc.tmux import Tmux
from orqa.store.store import Store


@pytest.fixture
def client(tmp_path , monkeypatch):
    monkeypatch.setenv("ORQA_HOME", str(tmp_path / "data"))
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

def test_browser_route_redeems_code_for_signed_cookie(client):
    code = client.post("/api/auth/login", headers=_cli_headers(client)).json()["code"]
    response = client.post("/api/auth/browser", json={"code": code})
    assert response.status_code == 200
    cookie = response.cookies.get(COOKIE_NAME)
    assert cookie is not None
    result = client.app.state.auth.verify(cookie)
    assert result.ok is True
    assert result.payload["scope"] == "browser"
    assert result.payload["epoch"] == 0


def test_browser_cookie_carries_all_four_flags(client):
    code = client.post("/api/auth/login",
headers=_cli_headers(client)).json()["code"]
    response = client.post("/api/auth/browser", json={"code": code})
    set_cookie = response.headers["set-cookie"]
    assert COOKIE_NAME + "=" in set_cookie
    assert "Max-Age=604800" in set_cookie
    assert "Path=/" in set_cookie
    assert "HttpOnly" in set_cookie
    assert "SameSite=strict" in set_cookie


def test_browser_response_never_exposes_token_in_json(client):
    code = client.post("/api/auth/login",
headers=_cli_headers(client)).json()["code"]
    response = client.post("/api/auth/browser", json={"code": code})
    assert "token" not in response.json()


def test_check_reports_browser_scope_for_valid_cookie(client):
    code = client.post("/api/auth/login",
headers=_cli_headers(client)).json()["code"]
    cookie = client.post("/api/auth/browser", json={"code":
code}).cookies.get(COOKIE_NAME)
    response = client.get("/api/auth/check", cookies={COOKIE_NAME:
cookie})
    assert response.status_code == 200
    assert response.json() == {"ok": True, "scope": "browser"}


def test_check_reports_cli_scope_for_valid_bearer(client):
    response = client.get("/api/auth/check",
headers=_cli_headers(client))
    assert response.status_code == 200
    assert response.json() == {"ok": True, "scope": "cli"}


def test_check_prefers_bearer_when_both_present(client):
    code = client.post("/api/auth/login",
headers=_cli_headers(client)).json()["code"]
    cookie = client.post("/api/auth/browser", json={"code":
code}).cookies.get(COOKIE_NAME)
    response = client.get(
        "/api/auth/check",
        headers=_cli_headers(client),
        cookies={COOKIE_NAME: cookie},
    )
    assert response.json()["scope"] == "cli"


def test_check_without_credentials_is_401(client):
    assert client.get("/api/auth/check").status_code == 401


def test_check_with_expired_cookie_is_401(client, monkeypatch):
    code = client.post("/api/auth/login",
headers=_cli_headers(client)).json()["code"]
    cookie = client.post("/api/auth/browser", json={"code":
code}).cookies.get(COOKIE_NAME)
    monkeypatch.setattr("orqa.daemon.auth.now_ms", lambda:
999999999999999)
    response = client.get("/api/auth/check", cookies={COOKIE_NAME:
cookie})
    assert response.status_code == 401


def test_logout_clears_cookie_without_needing_a_token(client):
    response = client.post("/api/auth/logout")
    assert response.status_code == 200
    set_cookie = response.headers["set-cookie"]
    assert COOKIE_NAME + "=" in set_cookie
    assert "Max-Age=0" in set_cookie
    assert "Path=/" in set_cookie


def test_full_browser_session_lifecycle(client):
    code = client.post("/api/auth/login",
headers=_cli_headers(client)).json()["code"]
    client.post("/api/auth/browser", json={"code": code})
    assert client.get("/api/auth/check").json()["scope"] == "browser"
    client.post("/api/auth/logout")
    assert client.get("/api/auth/check").status_code == 401


def _login(client) -> str:
    """Mint a browser session and return its cookie value."""
    code = client.post("/api/auth/login",
headers=_cli_headers(client)).json()["code"]
    return client.post("/api/auth/browser", json={"code":
code}).cookies.get(COOKIE_NAME)


def test_sessions_lists_minted_browser_sessions(client):
    _login(client)
    _login(client)
    response = client.get("/api/auth/sessions", headers=_cli_headers(client))
    assert response.status_code == 200
    body = response.json()
    assert len(body["sessions"]) == 2
    assert body["sessions"][0]["issuedAt"] >= body["sessions"][1]["issuedAt"]


def test_sessions_marks_the_current_token(client):
    cookie = _login(client)
    response = client.get("/api/auth/sessions", cookies={COOKIE_NAME:
cookie})
    body = response.json()
    assert body["currentTokenId"] == body["sessions"][0]["tokenId"]


def test_revoke_one_kills_only_that_session(client):
    _login(client)                       # the older band
    cookie_new = _login(client)          # the newest -> sessions[0]
    target = client.get("/api/auth/sessions",
headers=_cli_headers(client)).json()["sessions"][0]["tokenId"]
    response = client.post(f"/api/auth/sessions/{target}/revoke",
headers=_cli_headers(client))
    assert response.status_code == 200
    assert client.get("/api/auth/check", cookies={COOKIE_NAME:
cookie_new}).status_code == 401
    body = client.get("/api/auth/sessions",
headers=_cli_headers(client)).json()
    assert len(body["sessions"]) == 1


def test_revoke_unknown_session_is_404(client):
    response = client.post("/api/auth/sessions/ghost/revoke",
headers=_cli_headers(client))
    assert response.status_code == 404


def test_revoke_all_kills_every_browser_token_but_not_cli(client):
    cookie_a = _login(client)
    cookie_b = _login(client)
    response = client.post("/api/auth/revoke-browser",
headers=_cli_headers(client))
    assert response.status_code == 200
    assert client.get("/api/auth/check", cookies={COOKIE_NAME:
cookie_a}).status_code == 401
    assert client.get("/api/auth/check", cookies={COOKIE_NAME:
cookie_b}).status_code == 401
    body = client.get("/api/auth/sessions",
headers=_cli_headers(client)).json()
    assert body["sessions"] == []
    assert client.get("/api/auth/check",
headers=_cli_headers(client)).status_code == 200


def test_revoke_all_persists_the_new_epoch(client):
    response = client.post("/api/auth/revoke-browser",
headers=_cli_headers(client))
    new_epoch = response.json()["browserEpoch"]
    assert load_config()["browserEpoch"] == new_epoch


def test_fresh_login_after_revoke_all_works(client):
    client.post("/api/auth/revoke-browser", headers=_cli_headers(client))
    cookie = _login(client)
    assert client.get("/api/auth/check", cookies={COOKIE_NAME:
cookie}).status_code == 200
