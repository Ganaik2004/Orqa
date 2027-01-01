from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from orqa.daemon.events import ServerEvent
from orqa.store.store import Store

router = APIRouter(prefix="/sessions", tags=["sessions"])


class RenameBody(BaseModel):
    name: str


class MessageBody(BaseModel):
    text: str


def _session_or_404(store: Store, session_id: str):
    session = store.get_session(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found.")
    return session


@router.get("")
def sessions_list(request: Request, project: str | None = None) -> list[dict]:
    store = request.app.state.store
    if project is not None:
        sessions = store.get_sessions_for_project(project)
    else:
        sessions = []
        for proj in store.get_all_projects():
            sessions.extend(store.get_sessions_for_project(proj.id))
    return [s.to_wire() for s in sessions]


@router.get("/{session_id}")
def sessions_get(request: Request, session_id: str) -> dict:
    store = request.app.state.store
    return _session_or_404(store, session_id).to_wire()


@router.post("/{session_id}/messages")
async def sessions_send_message(request: Request, session_id: str,
body: MessageBody) -> dict:
    store = request.app.state.store
    session = _session_or_404(store, session_id)

    adapter = request.app.state.adapters.get(session_id)
    if adapter is None:
        raise HTTPException(status_code=503, detail="No agent adapter for this session.")

    bus = request.app.state.bus

    from orqa.services.session_manager import run_turn

    await run_turn(
        adapter=adapter,
        store=store,
        session=session,
        prompt=body.text,
        bus=bus,
    )

    return {"status": "accepted", "session_id": session_id}


@router.get("/{session_id}/events")
def sessions_get_events(
    request: Request, session_id: str, after_seq: int = 0, limit:
int = 50
) -> list[dict]:
    store = request.app.state.store
    _session_or_404(store, session_id)
    events = store.get_chat_events(session_id, after_seq=after_seq,
limit=limit)
    return [e.to_wire() for e in events]


@router.post("/{session_id}/rename")
def sessions_rename(request: Request, session_id: str, body:
RenameBody) -> dict:
    store = request.app.state.store
    _session_or_404(store, session_id)
    store.rename_session(session_id, body.name)
    renamed = _session_or_404(store, session_id)
    bus = request.app.state.bus
    bus.publish(ServerEvent(type="session:updated",
payload=renamed.to_wire()))
    return {"renamed": session_id, "name": body.name}