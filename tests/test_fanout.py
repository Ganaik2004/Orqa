import asyncio

from fastapi.testclient import TestClient

from orqa.daemon.app import build_app
from orqa.daemon.auth import AuthState, TokenScope
from orqa.daemon.events import EventBus, ServerEvent
from orqa.daemon.fanout import run_fanout
from orqa.daemon.ws_hub import WsHub
from orqa.proc.tmux import Tmux
from orqa.store.store import Store


class FakeConnection:
    def __init__(self) -> None:
        self.sent : list[dict[str , object]] = []

    def send(self , message : dict[str , object]) -> None:
        self.sent.append(message)


def _state_event(state : str) -> ServerEvent:
    return ServerEvent(type = "session:state" , payload = {"sessionId" : "s1" , "state" : state})


def test_fanout_broadcasts_every_published_event():
    hub = WsHub()
    a = FakeConnection()
    b = FakeConnection()
    hub.register_connection(a)
    hub.register_connection(b)
    bus = EventBus()

    async def scenario() -> tuple[list[dict[str , object]] , list[dict[str , object]]]:
        task = asyncio.create_task(run_fanout(bus , hub))
        bus.publish(_state_event("working"))
        bus.publish(_state_event("exited"))
        bus.close()
        await task
        return a.sent , b.sent

    a_sent , b_sent = asyncio.run(scenario())
    expected = [
        {"type" : "session:state" , "sessionId" : "s1" , "state" : "working"},
        {"type" : "session:state" , "sessionId" : "s1" , "state" : "exited"},
    ]
    assert a_sent == expected
    assert b_sent == expected


def test_fanout_stops_when_the_bus_is_closed():
    hub = WsHub()
    a = FakeConnection()
    hub.register_connection(a)
    bus = EventBus()

    async def scenario() -> None:
        task = asyncio.create_task(run_fanout(bus , hub))
        bus.close()
        await task

    asyncio.run(scenario())
    assert a.sent == []


def test_fanout_skips_unregistered_connections():
    hub = WsHub()
    a = FakeConnection()
    b = FakeConnection()
    hub.register_connection(a)
    hub.register_connection(b)
    hub.unregister_connection(b)
    bus = EventBus()

    async def scenario() -> list[dict[str , object]]:
        task = asyncio.create_task(run_fanout(bus , hub))
        bus.publish(_state_event("working"))
        bus.close()
        await task
        return a.sent

    assert asyncio.run(scenario()) == [{"type" : "session:state" , "sessionId" : "s1" , "state" : "working"}]

def test_published_event_reaches_a_connected_socket():
    auth = AuthState("test-secret" , 0)
    app = build_app(store = Store() , tmux = Tmux() , version = "0.0.1" , port = 7421 , started_at = 0.0 , auth = auth)
    token = auth.mint(TokenScope.BROWSER)
    with TestClient(app) as client:
        with client.websocket_connect(f"/ws?token={token}") as ws:
            client.app.state.bus.publish(_state_event("working"))
            assert ws.receive_json() == {"type" : "session:state" , "sessionId" : "s1" , "state" : "working"}