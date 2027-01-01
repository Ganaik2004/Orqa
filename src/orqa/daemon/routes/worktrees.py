import asyncio

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from orqa.daemon.events import ServerEvent
from orqa.daemon.routes.errors import raise_http
from orqa.errors import CliError
from orqa.git_utils.worktree_service import normalize_worktree_name, remove_worktree_record
from orqa.services.session_manager import start_session_for_prompt
from orqa.services.worktree_service import create_worktree, get_worktree, list_worktrees
from orqa.session_id import generate_session_id
from orqa.timeutil import now_iso
from orqa.types import AgentSession, LifecycleState

router = APIRouter(prefix="/worktrees", tags=["worktrees"])


class WorktreeCreateBody(BaseModel):
    projectId: str
    name: str | None = None
    base: str | None = None
    branch: str | None = None
    prompt: str | None = None


class WorktreeRenameBody(BaseModel):
    name: str


@router.get("")
def worktrees_list(request: Request, project: str | None = None) -> list[dict]:
    return [w.to_wire() for w in list_worktrees(request.app.state.store, project)]


@router.post("")
async def worktrees_create(request: Request, body: WorktreeCreateBody) -> dict:
    store = request.app.state.store
    bus = request.app.state.bus
    try:
        worktree = await asyncio.to_thread(
            create_worktree,
            store,
            project_id=body.projectId,
            name=body.name,
            base=body.base,
            branch=body.branch,
            prompt=body.prompt,
        )
    except CliError as e:
        raise_http(e)
    bus.publish(ServerEvent(type="worktree:created", payload=worktree.to_wire()))

    prompt = (body.prompt or "").strip()
    if prompt:
        now = now_iso()
        session = AgentSession(
            id=generate_session_id(worktree.id, "a"),
            worktree_id=worktree.id,
            project_id=worktree.project_id,
            name=worktree.name,
            cli="command-code",
            status=LifecycleState.NOT_STARTED,
            created_at=now,
            updated_at=now,
            last_activity_at=now,
        )
        store.add_session(session)
        bus.publish(ServerEvent(type="session:created", payload=session.to_wire()))

        adapter = request.app.state.adapter_factory()
        request.app.state.adapters[session.id] = adapter
        task = await start_session_for_prompt(adapter, store, session, worktree.path, prompt, bus)
        if task is None:
            request.app.state.adapters.pop(session.id, None)
        else:
            request.app.state.tasks.add(task)
            task.add_done_callback(request.app.state.tasks.discard)

    return worktree.to_wire()


@router.get("/{worktree_id}")
def worktrees_info(request: Request, worktree_id: str) -> dict:
    worktree = get_worktree(request.app.state.store, worktree_id)
    if worktree is None:
        raise HTTPException(status_code=404, detail=f"Worktree '{worktree_id}' not found.")
    return worktree.to_wire()


@router.delete("/{worktree_id}")
def worktree_remove(request: Request, worktree_id: str, purge: bool = False) -> dict:
    worktree = get_worktree(request.app.state.store, worktree_id)
    if worktree is None:
        raise HTTPException(status_code=404, detail=f"Worktree '{worktree_id}' not found.")
    try:
        remove_worktree_record(request.app.state.store, worktree, purge)
    except CliError as e:
        raise_http(e)
    request.app.state.bus.publish(ServerEvent(type="worktree:deleted", payload={"worktreeId": worktree_id}))
    return {"removed": worktree_id}


@router.post("/{worktree_id}/rename")
def worktrees_rename(request: Request, worktree_id: str, body: WorktreeRenameBody) -> dict:
    if get_worktree(request.app.state.store, worktree_id) is None:
        raise HTTPException(status_code=404, detail=f"Worktree '{worktree_id}' not found.")
    value = normalize_worktree_name(body.name)
    request.app.state.store.rename_worktree(worktree_id, value)
    updated = get_worktree(request.app.state.store, worktree_id)
    if updated is not None:
        request.app.state.bus.publish(ServerEvent(type="worktree:updated", payload=updated.to_wire()))
    return {"renamed": worktree_id, "name": value}


@router.post("/{worktree_id}/done")
def worktrees_done(request: Request, worktree_id: str) -> dict:
    if get_worktree(request.app.state.store, worktree_id) is None:
        raise HTTPException(status_code=404, detail=f"Worktree '{worktree_id}' not found.")

    updated = 0
    for session in request.app.state.store.get_sessions_for_worktree(worktree_id):
        if session.status == LifecycleState.DONE:
            continue
        request.app.state.store.update_session_status(session.id, LifecycleState.DONE)
        request.app.state.bus.publish(
            ServerEvent(type="session:state", payload={"sessionId": session.id, "state": LifecycleState.DONE.value})
        )
        updated += 1

    return {"ok": True, "updated": updated}
