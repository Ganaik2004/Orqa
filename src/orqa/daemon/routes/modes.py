from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from orqa.agents.modes import add_mode, edit_mode, load_modes, remove_mode, reset_mode
from orqa.daemon.events import ServerEvent

router = APIRouter(prefix="/modes" , tags = ["modes"])

class ModeAddBody(BaseModel):
    name : str 
    cli : str
    context : str 
    model : str | None = None

class ModeEditBody(BaseModel):
    name: str
    cli: str
    context: str
    model: str | None = None

@router.get("")
def modes_list() -> list[dict]:
    return [m.to_wire() for m in load_modes()]

@router.post("")
def modes_add(request : Request ,body: ModeAddBody) -> dict:
    try:
        mode = add_mode(
            name=body.name, cli=body.cli, context=body.context, model=body.model
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    request.app.state.bus.publish(ServerEvent(type = "mode:created" , payload = mode.to_wire()))
    return mode.to_wire()


@router.delete("/{mode_id}")
def modes_remove(request : Request ,mode_id: str) -> dict:
    if not remove_mode(mode_id):
        raise HTTPException(status_code=404, detail=f"Mode '{mode_id}' not found.")
    request.app.state.bus.publish(ServerEvent(type = "mode:deleted" , payload = {"modeId" : mode_id}))
    return {"removed": mode_id}


@router.post("/{mode_id}")
def modes_edit(request: Request, mode_id: str, body: ModeEditBody) -> dict:
    try:
        mode = edit_mode(
            mode_id=mode_id, name=body.name, cli=body.cli, context=body.context, model=body.model
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    if mode is None:
        raise HTTPException(status_code=404, detail=f"Mode '{mode_id}' not found.")
    request.app.state.bus.publish(ServerEvent(type="mode:updated", payload=mode.to_wire()))
    return mode.to_wire()


@router.post("/{mode_id}/reset")
def modes_reset(request: Request, mode_id: str) -> dict:
    try:
        mode = reset_mode(mode_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    if mode is None:
        raise HTTPException(status_code=404, detail=f"Mode '{mode_id}' not found.")
    request.app.state.bus.publish(ServerEvent(type="mode:updated", payload=mode.to_wire()))
    return mode.to_wire()