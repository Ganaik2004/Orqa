from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from orqa.daemon.events import ServerEvent
from orqa.types import SessionNameSource

router = APIRouter(prefix="/sessions", tags=["sessions"])


class RenameBody(BaseModel):
    name: str


class SessionReorderBody(BaseModel):
    sortOrder: float


def _session_or_404(store, session_id: str):
    session = store.get_session(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found.")
    return session


def _list_sessions(store, project: str | None):
    if project is not None:
        return store.get_sessions_for_project(project)
    sessions = []
    for proj in store.get_all_projects():
        sessions.extend(store.get_sessions_for_project(proj.id))
    return sessions


@router.get("")
def sessions_list(request: Request, project: str | None = None) -> list[dict]:
    return [s.to_wire() for s in _list_sessions(request.app.state.store, project)]


@router.get("/{session_id}")
def sessions_get(request: Request, session_id: str) -> dict:
    return _session_or_404(request.app.state.store, session_id).to_wire()


@router.post("/{session_id}/rename")
def sessions_rename(request: Request, session_id: str, body: RenameBody) -> dict:
    _session_or_404(request.app.state.store, session_id)
    request.app.state.store.rename_session(session_id, body.name, SessionNameSource.USER)
    renamed = _session_or_404(request.app.state.store, session_id)
    request.app.state.bus.publish(ServerEvent(type="session:updated", payload=renamed.to_wire()))
    return {"renamed": session_id, "name": body.name}


@router.post("/{session_id}/reorder")
def sessions_reorder(request: Request, session_id: str, body: SessionReorderBody) -> dict:
    if not request.app.state.store.set_session_sort_order(session_id, body.sortOrder):
        raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found.")
    updated = request.app.state.store.get_session(session_id)
    if updated is not None:
        request.app.state.bus.publish(ServerEvent(type="session:updated", payload=updated.to_wire()))
    return {"reordered": session_id, "sortOrder": body.sortOrder}
