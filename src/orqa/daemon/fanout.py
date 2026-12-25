from orqa.daemon.events import EventBus, ServerEvent
from orqa.daemon.ws_hub import WsHub
from orqa.daemon.ws_protocol import ws_message_from_event


async def run_fanout(bus : EventBus , hub : WsHub) -> None:
    """The mail clerk: drain the bus and announce each event on every line.

    One event in, one broadcast out. The loop ends when the bus is closed
    (next_event returns None) — the daemon's shutdown signal.
    """
    while True:
        event : ServerEvent | None = await bus.next_event()
        if event is None:
            return
        hub.broadcast_all(ws_message_from_event(event))