import time
import uuid

import pytest
from fastapi.testclient import TestClient

from orqa.daemon.app import build_app
from orqa.daemon.auth import AuthState, TokenScope
from orqa.proc.tmux import NewSessionOptions, Tmux
from orqa.store.store import Store
from orqa.timeutil import now_iso
from orqa.types import LifecycleState, Project, Session, SessionType


@pytest.fixture
def daemon(tmp_path):
    socket = f"orqa-ws-{uuid.uuid4().hex[:8]}"
    tmux = Tmux.with_socket(socket)
    store = Store(db_path=tmp_path / "t.db")
    project = Project(
        id="p1", name="ws", path="/tmp/ws", prefix="ws", is_git=False, created_at=now_iso()
    )
    store.add_project(project)
    session = Session(
        id="s1", project_id="p1", sort_order=0.0, type=SessionType.TERMINAL,
        tmux_name="web", use_tmux=True, state=LifecycleState.WORKING,
        last_transition_at=now_iso(),
    )
    store.add_session(session)
    tmux.new_session(NewSessionOptions(name="web"))
    auth = AuthState("test-secret", 0)
    app = build_app(store=store, tmux=tmux, version="0.0.1", port=7421, started_at=0.0, auth=auth)
    client = TestClient(app)
    yield client, auth, tmux
    client.close()
    store.close()
    tmux.kill_server()


def _wait_for_output(ws, needle, max_messages=200):
    text = ""
    for _ in range(max_messages):
        msg = ws.receive_json()
        if msg["type"] == "session:output":
            text += msg["chunk"]
            if needle in text:
                return True, text
    return False, text


def test_open_missing_session_answers_gone(daemon):
    client, auth, _ = daemon
    token = auth.mint(TokenScope.BROWSER)
    with client.websocket_connect(f"/ws?token={token}") as ws:
        ws.send_text('{"type" : "session:open" , "sessionId" : "nope" , "cols" : 80 , "rows" : 24}')
        msg = ws.receive_json()
    assert msg["type"] == "session:error"
    assert msg["reason"] == "gone"


def test_open_dead_session_answers_gone(daemon):
    client, auth, tmux = daemon
    # A keeper session keeps the server alive, so the probe hears tmux's own
    # "can't find session" words. Without it, killing the LAST session makes
    # the server shut itself down — unreachable, not missing, and the honest
    # answer becomes transient (see the dead-server test below).
    tmux.new_session(NewSessionOptions(name="keeper"))
    tmux.kill_session("web")
    token = auth.mint(TokenScope.BROWSER)
    with client.websocket_connect(f"/ws?token={token}") as ws:
        ws.send_text('{"type" : "session:open" , "sessionId" : "s1" , "cols" : 80 , "rows" : 24}')
        msg = ws.receive_json()
    assert msg["type"] == "session:error"
    assert msg["reason"] == "gone"


def test_open_attaches_and_streams_output(daemon):
    client, auth, _ = daemon
    token = auth.mint(TokenScope.BROWSER)
    with client.websocket_connect(f"/ws?token={token}") as ws:
        ws.send_text('{"type" : "session:open" , "sessionId" : "s1" , "cols" : 80 , "rows" : 24}')
        first = ws.receive_json()
        assert first["type"] == "session:opened"
        found, _ = _wait_for_output(ws, "")
        assert found, "no output chunks arrived after open"


def test_input_reaches_the_session(daemon):
    client, auth, _ = daemon
    token = auth.mint(TokenScope.BROWSER)
    with client.websocket_connect(f"/ws?token={token}") as ws:
        ws.send_text('{"type" : "session:open" , "sessionId" : "s1" , "cols" : 80 , "rows" : 24}')
        assert ws.receive_json()["type"] == "session:opened"
        ws.send_text('{"type" : "session:input" , "sessionId" : "s1" , "data" : "echo ws-marker-42\\n"}')
        found, text = _wait_for_output(ws, "ws-marker-42")
        assert found, text


def test_resize_flows_to_the_session(daemon):
    client, auth, _ = daemon
    token = auth.mint(TokenScope.BROWSER)
    with client.websocket_connect(f"/ws?token={token}") as ws:
        ws.send_text('{"type" : "session:open" , "sessionId" : "s1" , "cols" : 80 , "rows" : 24}')
        assert ws.receive_json()["type"] == "session:opened"
        ws.send_text('{"type" : "session:resize" , "sessionId" : "s1" , "cols" : 120 , "rows" : 40}')
        ws.send_text('{"type" : "session:input" , "sessionId" : "s1" , "data" : "stty size\\n"}')
        found, text = _wait_for_output(ws, "40 120")
        assert found, text


def test_close_detaches_the_view_but_keeps_the_session(daemon):
    client, auth, tmux = daemon
    token = auth.mint(TokenScope.BROWSER)
    with client.websocket_connect(f"/ws?token={token}") as ws:
        ws.send_text('{"type" : "session:open" , "sessionId" : "s1" , "cols" : 80 , "rows" : 24}')
        assert ws.receive_json()["type"] == "session:opened"
        ws.send_text('{"type" : "session:close" , "sessionId" : "s1"}')
        time.sleep(0.3)
    assert tmux.has_session("web") is True, "closing the view must never kill the kitchen"


def test_disconnect_detaches_every_stream(daemon):
    client, auth, tmux = daemon
    token = auth.mint(TokenScope.BROWSER)
    with client.websocket_connect(f"/ws?token={token}") as ws:
        ws.send_text('{"type" : "session:open" , "sessionId" : "s1" , "cols" : 80 , "rows" : 24}')
        assert ws.receive_json()["type"] == "session:opened"
    time.sleep(0.3)
    assert tmux.has_session("web") is True, "a dropped socket must not kill the kitchen"

def test_open_with_dead_tmux_server_is_transient(daemon):
    client, auth, tmux = daemon
    tmux.kill_server()  # the whole kitchen burns down, not just the session
    token = auth.mint(TokenScope.BROWSER)
    with client.websocket_connect(f"/ws?token={token}") as ws:
        ws.send_text('{"type" : "session:open" , "sessionId" : "s1" , "cols" : 80 , "rows" : 24}')
        msg = ws.receive_json()
    assert msg["type"] == "session:error"
    assert msg["reason"] == "transient"