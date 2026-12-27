import asyncio
import json

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from orqa.daemon.auth import AuthState
from orqa.daemon.origin import origin_allowed
from orqa.daemon.routes.auth import COOKIE_NAME
from orqa.daemon.streams.terminal import TmuxStream
from orqa.daemon.ws_hub import WsHub
from orqa.daemon.ws_protocol import (
    ClientMessage,
    error_message,
    opened_message,
    output_message,
    parse_client_message,
    pong_message,
)
from orqa.proc.tmux import SessionProbe, Tmux, TmuxError
from orqa.store.store import Store

AUTH_EXPIRED_CODE = 4401
AUTH_EXPIRED_REASON = "Session expired or revoked"


router = APIRouter()

class SocketConnection:
    def __init__(self , websocket : WebSocket) -> None:
        self._websocket = websocket
        self._outbox : asyncio.Queue[dict[str , object] | None] = asyncio.Queue()
        self._subscriptions : set[str] = set()
        self.open_streams: dict[str, TmuxStream] = {}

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

    def forget_stream(self, session_id: str, stream: TmuxStream) -> None:
        """Forget a stream only if it is still the registered one.

        A stream that died on its own can race a fresh open: its late
        cleanup must never unregister the newer stream. Object identity
        (`is`) is the guard — the same idea as the reference's pointer
        comparison.
        """
        if self.open_streams.get(session_id) is stream:
            self.open_streams.pop(session_id, None)

    def detach_all_streams(self) -> None:
        """The socket is dying: every hidden client this connection opened dies
        with it. The tmux sessions themselves are never touched."""
        streams = list(self.open_streams.values())
        self.open_streams.clear()
        for stream in streams:
            stream.detach()

def _credential(websocket : WebSocket) -> str | None:
    cookie = websocket.cookies.get(COOKIE_NAME)
    if cookie:
        return cookie
    return websocket.query_params.get("token")


def _wire_stream(conn: SocketConnection, session_id: str, stream: TmuxStream) -> None:
    """Point the stream's callbacks at the connection, crossing the thread
    boundary with the P8 habit: build the message here, send it on the loop."""
    loop = asyncio.get_running_loop()

    def on_chunk(chunk: str) -> None:
        loop.call_soon_threadsafe(conn.send, output_message(session_id, chunk))

    def on_close() -> None:
        loop.call_soon_threadsafe(conn.forget_stream, session_id, stream)

    stream.on_chunk = on_chunk
    stream.on_close = on_close


def handle_session_open(conn: SocketConnection, store: Store, tmux: Tmux, msg: ClientMessage) -> None:
    session_id = str(msg.payload["sessionId"])
    cols = int(msg.payload["cols"])
    rows = int(msg.payload["rows"])

    session = store.get_session(session_id)
    if session is None:
        conn.send(error_message(session_id, f"Session '{session_id}' not found", "gone"))
        return
    if not session.use_tmux:
        conn.send(error_message(session_id, f"Session '{session_id}' does not use tmux", "gone"))
        return
    probe = tmux.probe_session(session.tmux_name)
    if probe is SessionProbe.MISSING:
        conn.send(error_message(session_id, f"Session '{session_id}' not running", "gone"))
        return
    if probe is SessionProbe.UNREACHABLE:
        conn.send(
            error_message(session_id, f"Could not reach tmux for session '{session_id}'", "transient")
        )
        return

    # A stale stream would echo old output into the new view (the 's' -> 'ss'
    # bug class): forget it first, then tear it down. The identity guard
    # makes the old silencing hack unnecessary — the dying stream's own
    # cleanup can no longer harm the replacement.
    stale = conn.open_streams.get(session_id)
    if stale is not None:
        conn.open_streams.pop(session_id, None)
        stale.detach()

    stream = TmuxStream(session.tmux_name, socket=tmux.socket)
    _wire_stream(conn, session_id, stream)
    conn.open_streams[session_id] = stream

    try:
        stream.attach(cols, rows)
    except OSError as exc:
        conn.open_streams.pop(session_id, None)
        conn.send(error_message(session_id, f"Could not open a terminal: {exc}", "transient"))
        return

    conn.send(opened_message(session_id))


def handle_session_input(conn: SocketConnection, store: Store, tmux: Tmux, msg: ClientMessage) -> None:
    session_id = str(msg.payload["sessionId"])
    data = str(msg.payload["data"])
    if not data:
        return  # an empty keystroke is nothing to do

    session = store.get_session(session_id)
    if session is None:
        conn.send(error_message(session_id, f"Session '{session_id}' not found", "gone"))
        return

    stream = conn.open_streams.get(session_id)
    if stream is not None and stream.is_attached():
        stream.write(data)
        return

    # No live stream: type through tmux directly so no keystroke is lost.
    try:
        tmux.send_keys_literal(session.tmux_name, data)
    except TmuxError as exc:
        conn.send(error_message(session_id, f"Failed to send input: {exc}", "transient"))


def handle_session_resize(conn: SocketConnection, store: Store, tmux: Tmux, msg: ClientMessage) -> None:
    session_id = str(msg.payload["sessionId"])
    cols = int(msg.payload["cols"])
    rows = int(msg.payload["rows"])

    session = store.get_session(session_id)
    if session is None:
        return  # a resize for an unknown session is not worth an error

    stream = conn.open_streams.get(session_id)
    if stream is not None:
        stream.resize(cols, rows)
        return
    # No stream: still reshape the window so the next attach starts right.
    try:
        tmux.resize_window(session.tmux_name, cols, rows)
    except TmuxError:
        pass


def handle_session_close(conn: SocketConnection, store: Store, tmux: Tmux, msg: ClientMessage) -> None:
    session_id = str(msg.payload["sessionId"])
    stream = conn.open_streams.get(session_id)
    if stream is None:
        return  # closing nothing is not an error
    conn.open_streams.pop(session_id, None)
    stream.detach()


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
    store = state.store
    tmux = state.tmux
    sender = asyncio.create_task(conn.run_sender())
    hub.register_connection(conn)
    try:
        while True:
            text = await websocket.receive_text()
            message = parse_client_message(text)
            if message.type == "ping":
                conn.send(pong_message())
            elif message.type == "subscribe":
                ids = [str(item) for item in message.payload["sessionIds"]]
                conn.subscribe(ids)
            elif message.type == "unsubscribe":
                ids = [str(item) for item in message.payload["sessionIds"]]
                conn.unsubscribe(ids)
            elif message.type == "session:open":
                handle_session_open(conn, store, tmux, message)
            elif message.type == "session:input":
                handle_session_input(conn, store, tmux, message)
            elif message.type == "session:resize":
                handle_session_resize(conn, store, tmux, message)
            elif message.type == "session:close":
                handle_session_close(conn, store, tmux, message)
    except WebSocketDisconnect:
        pass
    except ValueError as exc:
        await websocket.close(code = 1008 , reason = str(exc))
    finally:
        hub.unregister_connection(conn)
        conn.detach_all_streams()
        await conn.stop()
        await sender







