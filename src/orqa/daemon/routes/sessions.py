from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from orqa.agents.session_service import (
    get_output,
    list_sessions,
    send_message,
    terminate_session,
)
from orqa.proc.tmux import TmuxError

router = APIRouter(prefix="/sessions" , tags = ["sessions"])

class SendBody(BaseModel):
    data : str 
    sendEnter : bool = True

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

@router.post("/{session_id}/terminate")
def sessions_terminate(request: Request, session_id: str) -> dict:
    session = _session_or_404(request.app.state.store, session_id)
    try:
        survived = terminate_session(request.app.state.store,request.app.state.tmux, session)
    except TmuxError as e:
        raise HTTPException(status_code=409, detail=str(e)) from e
    return {"survived": survived}