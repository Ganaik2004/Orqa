from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from orqa.daemon.events import ServerEvent
from orqa.daemon.routes.errors import raise_http
from orqa.errors import CliError
from orqa.git_utils.worktree_service import normalize_worktree_name, remove_worktree_record
from orqa.services.worktree_service import create_worktree, get_worktree, list_worktrees
from orqa.timeutil import now_iso
from orqa.types import LifecycleState, SessionType

router = APIRouter(prefix="/worktrees", tags=["worktrees"])


class WorktreeCreateBody(BaseModel):
    projectId : str 
    name : str | None = None
    base : str | None = None
    branch  : str | None = None
    prompt : str | None = None

class WorktreeRenameBody(BaseModel):
    name : str

class WorktreeReorderBody(BaseModel):
    sortOrder: float

@router.get("")
def worktrees_list(request: Request, project: str | None = None) ->list[dict]:
    return [w.to_wire() for w in list_worktrees(request.app.state.store, project)]


@router.post("")
def worktrees_create(request: Request, body: WorktreeCreateBody) -> dict:
    try:
        worktree = create_worktree(
            request.app.state.store,
            request.app.state.tmux,
            project_id=body.projectId,
            name=body.name,
            base=body.base,
            branch=body.branch,
            prompt=body.prompt,
        )
    except CliError as e:
        raise_http(e)
    request.app.state.bus.publish(ServerEvent(type = "worktree:created" , payload = worktree.to_wire()))
    return worktree.to_wire()


@router.get("/{worktree_id}")
def worktrees_info(request: Request, worktree_id: str) -> dict:
    worktree = get_worktree(request.app.state.store, worktree_id)
    if worktree is None:
        raise HTTPException(status_code=404, detail=f"Worktree '{worktree_id}' not found.")
    return worktree.to_wire()

@router.delete("/{worktree_id}")
def worktree_remove(request : Request , worktree_id : str , purge : bool = False) -> dict:
    worktree = get_worktree(request.app.state.store, worktree_id)
    if worktree is None:
        raise HTTPException(status_code=404, detail=f"Worktree '{worktree_id}' not found.")
    try:
        remove_worktree_record(request.app.state.store, worktree, purge)
    except CliError as e:
        raise_http(e)
    request.app.state.bus.publish(ServerEvent(type =  "worktree:deleted" , payload = {"worktreeId" : worktree_id}))
    return {"removed": worktree_id}

@router.post("/{worktree_id}/rename")
def worktrees_rename(request: Request, worktree_id: str, body: WorktreeRenameBody) -> dict:
    if get_worktree(request.app.state.store, worktree_id) is None:
        raise HTTPException(status_code=404, detail=f"Worktree '{worktree_id}' not found.")
    value = normalize_worktree_name(body.name)
    request.app.state.store.rename_worktree(worktree_id, value)
    updated = get_worktree(request.app.state.store, worktree_id)
    if updated is not None:
        request.app.state.bus.publish(ServerEvent(type = "worktree:updated" , payload = updated.to_wire()))
    return {"renamed": worktree_id, "name": value}


@router.post("/{worktree_id}/done")
def worktrees_done(request: Request, worktree_id: str) -> dict:
    if get_worktree(request.app.state.store, worktree_id) is None:
        raise HTTPException(status_code=404, detail=f"Worktree '{worktree_id}' not found.")

    updated = 0
    terminals_released = 0
    for session in request.app.state.store.get_sessions_for_worktree(worktree_id):
        if session.type is SessionType.AGENT:
            if session.state is LifecycleState.DONE:
                continue
            request.app.state.tmux.kill_session(session.tmux_name)
            request.app.state.store.update_session_state(session.id, LifecycleState.DONE, None, now_iso())
            request.app.state.bus.publish(ServerEvent(type = "session:state" , payload = {"sessionId" : session.id , "state" :
  LifecycleState.DONE.value}))
            updated += 1
        else:
            if session.state is LifecycleState.EXITED:
                continue
            request.app.state.tmux.kill_session(session.tmux_name)
            request.app.state.store.update_session_state(session.id, LifecycleState.EXITED, None, now_iso())
            request.app.state.bus.publish(ServerEvent(type = "session:state" ,
                                                       payload = {"sessionId" : session.id , "state" : LifecycleState.EXITED.value}))
            terminals_released += 1

    return {"ok": True, "updated": updated, "terminalsReleased": terminals_released}




@router.post("/{worktree_id}/reorder")
def worktrees_reorder(request: Request, worktree_id: str, body: WorktreeReorderBody) -> dict:
    if not request.app.state.store.set_worktree_sort_order(worktree_id, body.sortOrder):
        raise HTTPException(status_code=404, detail=f"Worktree '{worktree_id}' not found.")
    updated = get_worktree(request.app.state.store, worktree_id)
    if updated is not None:
        request.app.state.bus.publish(ServerEvent(type="worktree:updated", payload=updated.to_wire()))
    return {"reordered": worktree_id, "sortOrder": body.sortOrder}