from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from orqa.agents.session_service import get_output, list_sessions, send_message, spawn_agent_session, spawn_plain_terminal, terminate_session
from orqa.daemon.events import ServerEvent
from orqa.daemon.routes.errors import raise_http
from orqa.errors import CliError
from orqa.proc.tmux import TmuxError
from orqa.types import Channel, LifecycleState, SessionNameSource

router = APIRouter(prefix="/sessions" , tags = ["sessions"])

class SendBody(BaseModel):
    data : str 
    sendEnter : bool = True

class RenameBody(BaseModel):
    name : str

class SessionReorderBody(BaseModel):
    sortOrder: float

class SpawnBody(BaseModel):
    worktreeId: str
    type: str = "agent"
    prompt: str | None = None
    name: str | None = None
    mode: str | None = None
    model: str | None = None
    channel: str = "tmux"

def _session_or_404(store , session_id : str):
    session = store.get_session(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found.")
    return session

@router.get("")
def sessions_list(request: Request, project: str | None = None) -> list[dict]:
    return [s.to_wire() for s in list_sessions(request.app.state.store, project)]

@router.get("/{session_id}")
def sessions_get(request: Request, session_id: str) -> dict:
        return _session_or_404(request.app.state.store, session_id).to_wire()

@router.post("/{session_id}/send")
def sessions_send(request: Request, session_id: str, body: SendBody) -> dict:
    session = _session_or_404(request.app.state.store, session_id)
    try:
        send_message(
            request.app.state.tmux,
            session,
            body.data,
            send_enter=body.sendEnter,
        )
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e)) from e
    return {"sent": True}

@router.get("/{session_id}/output")
def sessions_output(request: Request, session_id: str, lines: int = 100) -> dict:
    session = _session_or_404(request.app.state.store, session_id)
    return {"output": get_output(request.app.state.tmux, session, lines)}

@router.post("/{session_id}/rename")
def sessions_rename(request: Request, session_id: str, body: RenameBody) -> dict:
    _session_or_404(request.app.state.store, session_id)
    request.app.state.store.rename_session(session_id, body.name, SessionNameSource.USER)
    renamed = _session_or_404(request.app.state.store, session_id)
    request.app.state.bus.publish(ServerEvent(type = "session:updated" , payload = renamed.to_wire()))
    return {"renamed": session_id, "name": body.name}

@router.post("/{session_id}/terminate")
def sessions_terminate(request: Request, session_id: str) -> dict:
    session = _session_or_404(request.app.state.store, session_id)
    if session.is_main:
            raise HTTPException(
                status_code=400, detail="Cannot terminate the main session — create another session first."
            )
    try:
        survived = terminate_session(request.app.state.store,request.app.state.tmux, session)
    except TmuxError as e:
        raise HTTPException(status_code=409, detail=str(e)) from e
    request.app.state.bus.publish(ServerEvent(type = "session:state" , payload = {"sessionId" : session_id , "state" : LifecycleState.DONE.value}))
    return {"survived": survived}


@router.post("")
def sessions_spawn(request : Request , body : SpawnBody) -> dict:
    try:
        channel = Channel(body.channel)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Unknown channel '{body.channel}' (use tmux or json).") from None

    if body.type == "terminal":
        try:
            session = spawn_plain_terminal(
                request.app.state.store,
                request.app.state.tmux,
                worktree_id=body.worktreeId,
                name=body.name,
            )
        except CliError as e:
            raise_http(e)
        request.app.state.bus.publish(ServerEvent(type = "session:created" , payload = session.to_wire()))
        return session.to_wire()

    if body.type != "agent":
        raise HTTPException(status_code=400, detail=f"Unknown session type '{body.type}'.")

    try:
        session, ready, ready_signal = spawn_agent_session(
            request.app.state.store,
            request.app.state.tmux,
            worktree_id=body.worktreeId,
            prompt=body.prompt,
            name=body.name,
            channel=channel,
            model=body.model,
            mode=body.mode,
        )
    except CliError as e:
        raise_http(e)
    request.app.state.bus.publish(ServerEvent(type = "session:created" , payload = session.to_wire()))
    return {**session.to_wire(), "ready": ready, "readySignal": ready_signal}


@router.post("/{session_id}/reorder")
def sessions_reorder(request: Request, session_id: str, body: SessionReorderBody) -> dict:
    if not request.app.state.store.set_session_sort_order(session_id, body.sortOrder):
        raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found.")
    updated = request.app.state.store.get_session(session_id)
    if updated is not None:
        request.app.state.bus.publish(ServerEvent(type="session:updated", payload=updated.to_wire()))
    return {"reordered": session_id, "sortOrder": body.sortOrder}






























