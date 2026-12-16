from orqa.agents.session_service import create_main_session , spawn_terminal
from orqa.errors import CliError , ConflictError , ExitCode , NotFoundError

from orqa.git_utils.branch_validator import branch_exists_in_repo , validate_branch

from orqa.git_utils.worktree_service import create_worktree_record , worktree_path

from orqa.proc.tmux import Tmux, TmuxError
from orqa.store.store import Store
from orqa.timeutil import now_iso
from orqa.types import LifecycleState, Worktree


def list_worktree(store : Store , project_id : str | None) -> list[Worktree]:
    if project_id is not None:
        return store.get_worktrees_for_project(project_id)
    worktrees : list[Worktree] = []
    for project in store.get_all_projects():
        worktrees.extend(store.get_worktrees_for_project(project.d))
    return worktrees


def get_worktree(store : Store , worktree_id : str) -> Worktree | None:
    return store.get_worktree(worktree_id)


def create_worktree(
        store : Store ,
        tmux : Tmux , 
        * , 
        project_id : str ,
        name : str | None ,
        base : str | None , 
        branch : str | None , 
        prompt : str | None
        ) -> Worktree:
    project = store.get_project(project_id)
    if project is None:
        raise NotFoundError(f"Project '{project_id}' not found.")
    if not project.is_git:
        raise CliError(
            "This project isn't a git repository. Worktrees require git — "
            "run `git init` in the project directory, then retry.",
            ExitCode.CONFLICT,
        )

    base_branch = base or project.default_branch or "main" 

    if branch is not None:
        result = validate_branch(branch)
        if not result.ok:
            raise CliError(result.reason or "Invalid branch name.")
        if branch_exists_in_repo(project.path, branch):
            raise ConflictError(f"Branch '{branch}' already exists. Pick a different name.")

    if not branch_exists_in_repo(project.path, base_branch):
        raise CliError(f"Base branch '{base_branch}' not found locally.")

    worktree = create_worktree_record(store, project, branch, base_branch, prompt, name)

    main_session = create_main_session(
        store,
        project_id=project.id,
        worktree_id=worktree.id,
        name=worktree.name or worktree.branch,
    )
    try:
        spawn_terminal(tmux, main_session, worktree_path(project.id, worktree.id))
        store.update_session_state(main_session.id, LifecycleState.WORKING, None, now_iso())
    except TmuxError:
        pass

    return worktree

