from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from orqa.daemon.routes.errors import raise_http
from orqa.errors import CliError
from orqa.services.worktree_service import create_worktree, get_worktree, list_worktrees

router = APIRouter(prefix="/worktrees", tags=["worktrees"])


class WorktreeCreateBody(BaseModel):
    projectId : str 
    name : str | None = None
    base : str | None = None
    branch  : str | None = None
    prompt : str | None = None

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
    return worktree.to_wire()


@router.get("/{worktree_id}")
def worktrees_info(request: Request, worktree_id: str) -> dict:
    worktree = get_worktree(request.app.state.store, worktree_id)
    if worktree is None:
        raise HTTPException(status_code=404, detail=f"Worktree '{worktree_id}' not found.")
    return worktree.to_wire()