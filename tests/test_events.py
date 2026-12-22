import asyncio
import threading

import pytest

from orqa.daemon.events import EventBus, ServerEvent


def _state_event(state : str) -> ServerEvent:
    return ServerEvent(type = "session:state" , payload = {"sessionId" : "s1" , "state": state})


def test_publish_parks_until_a_consumer_drains():
    bus = EventBus()
    bus.publish(_state_event("working"))
    assert bus.pending_count == 1

    async def drain() -> ServerEvent | None:
        return await bus.next_event()

    event = asyncio.run(drain())
    assert event is not None
    assert event.type == "session:state"
    assert event.payload == {"sessionId" : "s1" , "state" : "working"}
    assert bus.pending_count == 0


def test_events_arrive_in_publish_order():
    bus = EventBus()
    bus.publish(_state_event("working"))
    bus.publish(_state_event("waiting_for_human"))
    bus.publish(_state_event("exited"))

    async def drain() -> list[str]:
        states : list[str] = []
        for _ in range(3):
            event = await bus.next_event()
            assert event is not None
            states.append(str(event.payload["state"]))
        return states

    assert asyncio.run(drain()) == ["working" , "waiting_for_human" , "exited"]

def test_publish_from_another_thread_is_safe():
    bus = EventBus()

    def writer() -> None:
        for state in ("working" , "waiting_for_human"):
            bus.publish(_state_event(state))

    async def drain() -> list[str]:
        thread = threading.Thread(target = writer , name = "fake-poller")
        thread.start()
        states : list[str] = []
        for _ in range(2):
            event = await bus.next_event()
            assert event is not None
            states.append(str(event.payload["state"]))
        thread.join()
        return states

    assert asyncio.run(drain()) == ["working" , "waiting_for_human"]


def test_next_event_waits_until_something_is_published():
    bus = EventBus()

    async def drain() -> str:
        event = await bus.next_event()
        assert event is not None
        return str(event.payload["state"])

    async def scenario() -> str:
        task = asyncio.create_task(drain())
        await asyncio.sleep(0)
        bus.publish(_state_event("working"))
        return await task

    assert asyncio.run(scenario()) == "working"

def test_close_unparks_the_consumer():
    bus = EventBus()
    bus.close()
    assert asyncio.run(bus.next_event()) is None


def test_empty_type_is_refused():
    bus = EventBus()
    with pytest.raises(ValueError , match = "cannot be empty"):
        bus.publish(ServerEvent(type = "" , payload = {}))
    assert bus.pending_count == 0