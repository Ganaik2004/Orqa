from orqa.daemon.ws_hub import WsHub


class FakeConnection:
    """A stand-in for a real socket: it only records what the hub hands it."""
    def __init__(self) -> None:
        self.sent : list[dict[str , object]] = []

    def send(self , message : dict[str , object]) -> None:
        self.sent.append(message)


def _wire(state : str) -> dict[str , object]:
    return {"type" : "session:state" , "sessionId" : "s1" , "state" : state}


def test_new_hub_has_no_connections():
    hub = WsHub()
    assert hub.connection_count == 0


def test_broadcast_reaches_every_registered_connection():
    hub = WsHub()
    a = FakeConnection()
    b = FakeConnection()
    hub.register_connection(a)
    hub.register_connection(b)
    hub.broadcast_all(_wire("working"))
    assert a.sent == [_wire("working")]
    assert b.sent == [_wire("working")]

def test_unregistered_connection_receives_nothing():
    hub = WsHub()
    a = FakeConnection()
    b = FakeConnection()
    hub.register_connection(a)
    hub.register_connection(b)
    hub.unregister_connection(b)
    hub.broadcast_all(_wire("waiting_for_human"))
    assert a.sent == [_wire("waiting_for_human")]
    assert b.sent == []


def test_connection_count_tracks_register_and_unregister():
    hub = WsHub()
    a = FakeConnection()
    b = FakeConnection()
    assert hub.connection_count == 0
    hub.register_connection(a)
    assert hub.connection_count == 1
    hub.register_connection(b)
    assert hub.connection_count == 2
    hub.unregister_connection(a)
    assert hub.connection_count == 1


def test_broadcast_with_no_connections_is_a_noop():
    hub = WsHub()
    hub.broadcast_all(_wire("exited"))


def test_registering_twice_does_not_duplicate():
    hub = WsHub()
    a = FakeConnection()
    hub.register_connection(a)
    hub.register_connection(a)
    assert hub.connection_count == 1
    hub.broadcast_all(_wire("working"))
    assert a.sent == [_wire("working")]


def test_unregister_unknown_connection_is_safe():
    hub = WsHub()
    hub.unregister_connection(FakeConnection())
    assert hub.connection_count == 0