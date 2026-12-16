from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from orqa.agents.modes import add_mode, load_modes, remove_mode

router = APIRouter(prefix="/modes" , tags = ["modes"])

class ModeAddBody(BaseModel):
    name : str 
    cli : str
    context : str 
    model : str | None = None

@router.get("")
def modes_list() -> list[dict]:
    return [m.to_wire() for m in load_modes()]

@router.post("")
def modes_add(body: ModeAddBody) -> dict:
    try:
        mode = add_mode(
            name=body.name, cli=body.cli, context=body.context, model=body.model
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    return mode.to_wire()


@router.delete("/{mode_id}")
def modes_remove(mode_id: str) -> dict:
    if not remove_mode(mode_id):
        raise HTTPException(status_code=404, detail=f"Mode '{mode_id}' not found.")
    return {"removed": mode_id}