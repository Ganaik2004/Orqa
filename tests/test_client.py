import subprocess
import threading
import time

import pytest
import uvicorn
from fastapi import Request

from orqa.cli.client import daemon_url, daemon_url_or_die, get, post
from orqa.daemon.app import build_app
from orqa.daemon.config import save_config
from orqa.daemon.port import find_free_port
from orqa.errors import ExitCode
from orqa.store.store import Store


@pytest.fixture(autouse=True)
def _isolated_home(tmp_path, monkeypatch):
    monkeypatch.setenv("ORQA_HOME", str(tmp_path / "data"))
    monkeypatch.delenv("ORQA_DAEMON_URL", raising=False)


@pytest.fixture
def daemon(tmp_path):
    port = find_free_port()
    save_config({"port": port})
    store = Store(db_path=tmp_path / "t.db")
    app = build_app(store=store, version="0.0.1",
port=port, started_at=time.monotonic())
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1",
port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    deadline = time.monotonic() + 5
    while not server.started:
        assert time.monotonic() < deadline, "uvicorn did not start in time"
        time.sleep(0.01)
    yield
    server.should_exit = True
    thread.join(timeout=5)


def test_daemon_url_env_override_wins(monkeypatch):
    monkeypatch.setenv("ORQA_DAEMON_URL", "http://127.0.0.1:9000/")
    assert daemon_url() == "http://127.0.0.1:9000"


def test_daemon_url_reads_config_port():
    save_config({"port": 7424})
    assert daemon_url() == "http://127.0.0.1:7424"


def test_daemon_url_none_without_config():
    assert daemon_url() is None


def test_daemon_url_or_die_exits_4():
    with pytest.raises(SystemExit) as exc:
        daemon_url_or_die()
    assert exc.value.code == int(ExitCode.DAEMON_DOWN)


def test_get_returns_response(daemon):
    response = get("/projects")
    assert response.status_code == 200
    assert response.json() == []


def test_error_status_maps_to_exit_code(daemon):
    with pytest.raises(SystemExit) as exc:
        get("/projects/ghost")
    assert exc.value.code == int(ExitCode.NOT_FOUND)


def test_post_round_trip(daemon, tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(repo)], check=True)
    subprocess.run(["git", "-C", str(repo), "config", "user.email", "a@b.c"], check=True)
    subprocess.run(["git", "-C", str(repo), "config", "user.name", "t"], check=True)
    subprocess.run(["git", "-C", str(repo), "commit", "--allow-empty", "-q", "-m", "init"], check=True)
    response = post("/projects", body={"path": str(repo), "name": "demo"})
    assert response.status_code == 200
    assert get("/projects").json()[0]["id"] == "demo"


def test_daemon_down_exits_4(daemon):
    save_config({"port": find_free_port()})
    with pytest.raises(SystemExit) as exc:
        get("/projects")
    assert exc.value.code == int(ExitCode.DAEMON_DOWN)

def _serve_with_echo(tmp_path, port):
    store = Store(db_path=tmp_path / "t.db")
    app = build_app(store=store, version="0.0.1",
port=port, started_at=time.monotonic())

    @app.get("/api/echo-auth")
    def echo_auth(request: Request):
        return {"authorization":
request.headers.get("authorization")}

    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1",
port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    deadline = time.monotonic() + 5
    while not server.started:
        assert time.monotonic() < deadline, "uvicorn did not start in time"
        time.sleep(0.01)
    return server, thread


def test_send_attaches_bearer_token_from_config(tmp_path):
    port = find_free_port()
    save_config({"port": port, "cliToken": "my-badge"})
    server, thread = _serve_with_echo(tmp_path, port)
    try:
        assert get("/echo-auth").json()["authorization"] == "Bearer my-badge"
    finally:
        server.should_exit = True
        thread.join(timeout=5)


def test_send_reads_token_fresh_on_each_call(tmp_path):
    port = find_free_port()
    save_config({"port": port, "cliToken": "badge-A"})
    server, thread = _serve_with_echo(tmp_path, port)
    try:
        assert get("/echo-auth").json()["authorization"] == "Bearer badge-A"
        save_config({"port": port, "cliToken": "badge-B"})
        assert get("/echo-auth").json()["authorization"] == "Bearer badge-B"
    finally:
        server.should_exit = True
        thread.join(timeout=5)


def test_send_sends_no_authorization_without_token(tmp_path):
    port = find_free_port()
    save_config({"port": port})
    server, thread = _serve_with_echo(tmp_path, port)
    try:
        assert get("/echo-auth").json()["authorization"] is None
    finally:
        server.should_exit = True
        thread.join(timeout=5)