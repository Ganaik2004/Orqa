import asyncio
import json

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from orqa.daemon.auth import AuthState
from orqa.daemon.origin import origin_allowed
from orqa.daemon.routes.auth import COOKIE_NAME
from orqa.daemon.ws_hub import WsHub
from orqa.daemon.ws_protocol import (
    parse_client_message,
    pong_message,
)

AUTH_EXPIRED_CODE = 4401
AUTH_EXPIRED_REASON = "Session expired or revoked"


router = APIRouter()

class SocketConnection:
    def __init__(self , websocket : WebSocket) -> None:
        self._websocket = websocket
        self._outbox : asyncio.Queue[dict[str , object] | None] = asyncio.Queue()
        self._subscriptions : set[str] = set()

    def send(self,  message : dict[str , object]) -> None:
        self._outbox.put_nowait(message)

    def subscribe(self , session_ids : list[str]) -> None:
        for sid in session_ids:
            self._subscriptions.add(sid)

    def unsubscribe(self , session_ids : list[str]) -> None:
        for sid in session_ids:
            self._subscriptions.discard(sid)

    @property
    def subscribed_ids(self) -> set[str]:
        return set(self._subscriptions)

    # the worker
    async def run_sender(self) -> None:
        # repeat until told to stop
        while True:
            # wait for the next message
            message = await self._outbox.get()
            # None is the stop signal
            if message is None:
                return
            try:
                # turn it into text and really send it
                await self._websocket.send_text(json.dumps(message))
            # sending failed, so the line is dead: stop quietly
            except Exception:
                return

    async def stop(self) -> None:
        """Close politely: after every already-queued message has been sent,
        the sender sees this sentinel and retires."""
        # "sentinel" = a special marker, here None
        self._outbox.put_nowait(None)

    

def _credential(websocket : WebSocket) -> str | None:
    cookie = websocket.cookies.get(COOKIE_NAME)
    if cookie:
        return cookie
    return websocket.query_params.get("token")












@router.websocket("/ws")
async def ws_endpoint(websocket : WebSocket) -> None:
    state = websocket.app.state
    auth : AuthState | None = state.auth
    hub : WsHub = state.hub

    origin = websocket.headers.get("origin")
    if origin is not None and not origin_allowed(origin , websocket.headers.get("host")):
        await websocket.close(code = 403)
        return

    await websocket.accept()

    token = _credential(websocket)
    if auth is None or token is None or not auth.verify(token).ok:
        await websocket.close(code = AUTH_EXPIRED_CODE , reason = AUTH_EXPIRED_REASON)
        return

    conn = SocketConnection(websocket)
    asyncio.create_task(conn.run_sender())
    hub.register_connection(conn)
    try:
        while True:
            text = await websocket.receive_text()
            message = parse_client_message(text)
            if message.type == "ping":
                conn.send(pong_message())
            elif message.type == "subscribe":
                raw_ids = message.payload.get("sessionIds")
                ids = [str(item) for item in (raw_ids if isinstance(raw_ids, list) else [])]
                conn.subscribe(ids)
            elif message.type == "unsubscribe":
                raw_ids = message.payload.get("sessionIds")
                ids = [str(item) for item in (raw_ids if isinstance(raw_ids, list) else [])]
                conn.unsubscribe(ids)
    except WebSocketDisconnect:
        pass
    except ValueError as exc:
        await websocket.close(code = 1008 , reason = str(exc))
    finally:
        hub.unregister_connection(conn)
        await conn.stop()






