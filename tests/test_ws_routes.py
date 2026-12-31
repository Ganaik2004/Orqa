import asyncio

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from orqa.daemon.app import build_app
from orqa.daemon.auth import AuthState, TokenScope
from orqa.daemon.routes.ws import SocketConnection
from orqa.store.store import Store


@pytest.fixture
def daemon():
    auth = AuthState("test-secret" , 0)
    app = build_app(store = Store() , version = "0.0.1" , port = 7421 , started_at = 0.0 , auth = auth)
    return TestClient(app) , auth 

def test_no_token_is_closed_with_4401(daemon):
    client , _ = daemon
    with client.websocket_connect("/ws") as ws:
        with pytest.raises(WebSocketDisconnect) as excinfo:
            ws.receive_text()
        assert excinfo.value.code == 4401


def test_bad_token_is_closed_with_4401(daemon):
    client , _ = daemon
    with client.websocket_connect("/ws?token=not.a.real.token") as ws:
        with pytest.raises(WebSocketDisconnect) as excinfo:
            ws.receive_text()
        assert excinfo.value.code == 4401

def test_valid_token_answers_ping_with_pong(daemon):
    client , auth = daemon
    token = auth.mint(TokenScope.BROWSER)
    with client.websocket_connect(f"/ws?token={token}") as ws:
        ws.send_text('{"type" : "ping"}')
        assert ws.receive_json() == {"type" : "pong"}


def test_hostile_origin_is_refused_with_403(daemon):
    client , auth = daemon
    token = auth.mint(TokenScope.BROWSER)
    with pytest.raises(WebSocketDisconnect) as excinfo:
        with client.websocket_connect(f"/ws?token={token}" , headers = {"origin" : "http://evil.example"}):
            pass
    assert excinfo.value.code == 403

def test_malformed_message_closes_with_1008(daemon):
    client , auth = daemon
    token = auth.mint(TokenScope.BROWSER)
    with client.websocket_connect(f"/ws?token={token}") as ws:
        ws.send_text("this is not json")
        with pytest.raises(WebSocketDisconnect) as excinfo:
            ws.receive_text()
        assert excinfo.value.code == 1008


def test_connection_registers_with_the_hub_and_leaves_on_close(daemon):
    client , auth = daemon
    token = auth.mint(TokenScope.BROWSER)
    hub = client.app.state.hub
    assert hub.connection_count == 0
    with client.websocket_connect(f"/ws?token={token}"):
        assert hub.connection_count == 1
    assert hub.connection_count == 0

class StubWebSocket:
    def __init__(self) -> None:
        self.sent : list[str] = []

    async def send_text(self , text : str) -> None:
        self.sent.append(text)


    def test_socket_connection_sends_in_order_and_drains_on_stop():
        stub = StubWebSocket()
        conn = SocketConnection(stub)

        async def scenario() -> list[str]:
            sender = asyncio.create_task(conn.run_sender())
            conn.send({"type" : "session:state" , "sessionId" : "s1" , "state" : "working"})
            conn.send({"type" : "session:state" , "sessionId" : "s1" , "state" : "exited"})
            await conn.stop()
            await sender
            return stub.sent

        assert asyncio.run(scenario()) == [
            '{"type": "session:state", "sessionId": "s1", "state": "working"}',
            '{"type": "session:state", "sessionId": "s1", "state": "exited"}',
        ]


    def test_socket_connection_subscription_bookkeeping():
        conn = SocketConnection(StubWebSocket())
        conn.subscribe(["s1" , "s2"])
        conn.subscribe(["s1"])
        assert conn.subscribed_ids == {"s1" , "s2"}
        conn.unsubscribe(["s1"])
        assert conn.subscribed_ids == {"s2"}
        conn.unsubscribe(["s1"])
        assert conn.subscribed_ids == {"s2"}

# NOTE: the `open_streams` / `forget_stream` stream-tracking helper and its
# test were removed for now. They describe a feature that is not implemented
# yet (agent message streaming / permission brokering, built in P14/P16).
# Re-add the test together with the implementation when that phase lands.