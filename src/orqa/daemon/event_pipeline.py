
from orqa.daemon.events import EventBus, ServerEvent
from orqa.store.store import Store
from orqa.types import ChatEvent


async def save_then_broadcast(event: ChatEvent, store: Store, bus: EventBus) -> None:
    """Save an event to the database, then broadcast it over WebSocket.

    Hard rule #4: save before broadcast. Always.
    """
    # 1. Check if event already exists (by seq).
    existing = store.get_chat_event(event.session_id, event.seq)

    if existing is not None:
        # Update in place: bump rev.
        event.rev = existing.rev + 1
        store.update_chat_event(event)
    else:
        # New event: insert.
        store.add_chat_event(event)

    # 2. Broadcast over WebSocket.
    bus.publish(ServerEvent(type="chat:event", payload=event.to_wire()))