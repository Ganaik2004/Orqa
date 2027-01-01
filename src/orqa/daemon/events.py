import asyncio
import queue
from dataclasses import dataclass


@dataclass(frozen=True)
class ServerEvent :
    type : str 
    payload : dict[str , object]

_CLOSED = object()

class EventBus:
    def __init__(self) -> None:
        self._pending : queue.Queue[ServerEvent | object] = queue.Queue()

    def publish(self , event : ServerEvent) -> None:
        if not event.type:
            raise ValueError("event type cannot be empty")
        self._pending.put(event)

    def close(self) -> None:
        self._pending.put(_CLOSED)

    @property
    def pending_count(self) -> int:
        return self._pending.qsize()

    async def next_event(self) -> ServerEvent | None:
        item = await asyncio.to_thread(self._pending.get)
        if item is _CLOSED:
            return None
        if isinstance(item, ServerEvent):
            return item
        return None





