import pytest
from fastapi.testclient import TestClient
from typer.testing import CliRunner

import orqa.cli.client as client_mod
from orqa.__main__ import app
from orqa.daemon.app import build_app
from orqa.daemon.auth import AuthState, TokenScope, new_secret
from orqa.store.store import Store

runner = CliRunner()


@pytest.fixture
def auth_daemon(tmp_path, monkeypatch):
    """A daemon WITH auth, and a _send that wears the CLI badge like
the real one does."""
    monkeypatch.setenv("ORQA_HOME", str(tmp_path / "data"))
    auth = AuthState(new_secret(), browser_epoch=0)
    test_client = TestClient(
        build_app(
            store=Store(),
            version="0.0.1",
            port=7421,
            started_at=0.0,
            auth=auth,
        )
    )
    cli_token = auth.mint(TokenScope.CLI)

    def _forward(method, path, **kwargs):
        kwargs.pop("timeout", None)
        return test_client.request(
            method, f"/api{path}", headers={"Authorization":
f"Bearer {cli_token}"}, **kwargs
        )

    monkeypatch.setattr(client_mod, "_send", _forward)
    yield test_client


def test_auth_login_prints_a_32_char_code(auth_daemon):
    result = runner.invoke(app, ["auth", "login"])
    assert result.exit_code == 0
    code = result.stdout.strip().splitlines()[-1]
    assert len(code) == 32
    assert all(c in "0123456789abcdef" for c in code)


def test_auth_login_dies_cleanly_without_auth(cli_daemon):
    result = runner.invoke(app, ["auth", "login"])
    assert result.exit_code == 1
    assert "error:" in result.stderr