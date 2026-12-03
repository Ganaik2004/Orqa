from collections.abc import Callable
from pathlib import Path

from orqa.errors import CliError, NotFoundError
from orqa.git_utils.branch_validator import branch_exists_in_repo, validate_branch
from orqa.git_utils.naming import slugify_prompt
from orqa.git_utils.repo import GitError, rev_parse, worktree_add, worktree_remove
from orqa.store.store import Store, data_home
from orqa.timeutil import now_iso, now_ms
from orqa.types import Project, Worktree

MAX_WORKTREE_NAME_LEN = 60


def _num_of(worktree_id: str) -> int | None:
    last = worktree_id.rsplit("-" , 1)[-1]
    return int(last)  if last.isdigit() else None


def reserve_next_worktree_num(
        prefix: str,
        next_num: int | None , 
        worktree_ids: list[str],
        dir_exists : Callable[[str] , bool]
)-> int:
    nums: list[int] = []
    for wid in worktree_ids:
        num = _num_of(wid)
        if num is not None:
            nums.append(num)
    seed = (max(nums) if nums else 0) + 1
    n = seed if next_num is None else next_num
    while dir_exists(f"{prefix}-{n}") or f"{prefix}-{n}" in worktree_ids:
        n += 1
    return n


def resolve_branch_for_create(repo_path : str , prompt : str | None , wt_id : str) -> tuple[str , bool]:
    if prompt:
        slug = slugify_prompt(prompt)
        if slug:
            candidates = [slug] + [f"{slug}-{i}" for i in range(2,22)]
            for candidate in candidates:
                if not validate_branch(candidate).ok:
                    continue
                if not branch_exists_in_repo(repo_path,candidate):
                    return (candidate , False)
    placeholder = f"wip/{wt_id}"
    if not branch_exists_in_repo(repo_path, placeholder):
        return (placeholder, True)
    for n in range(2, 1000):
        candidate = f"{placeholder}-{n}"
        if not branch_exists_in_repo(repo_path, candidate):
            return (candidate, True)
    return (f"{placeholder}-{now_ms()}", True)

def worktree_path(project_id : str , worktree_id : str) -> Path:
    return data_home()/"projects"/project_id/"worktrees"/worktree_id

def create_worktree_record(store : Store,
                           project : Project,
                           branch : str | None,
                           base_branch: str,
                           prompt : str | None,
                           name : str | None,
) -> Worktree:
    project_id  = project.id
    existing = store.get_worktrees_for_project(project_id)
    wt_num = reserve_next_worktree_num(prefix=project.prefix, 
                                       next_num = store.get_next_worktree_num(project_id) , 
                                       worktree_ids=[w.id for w in existing] , 
                                       dir_exists=lambda wt_id: worktree_path(project.id,wt_id).exists())

    store.set_next_worktree_num(project_id, wt_num+1)

    wt_id = f"{project.prefix}-{wt_num}"
    wt_path = worktree_path(project_id,wt_id)

    if branch is not None:
        resolved_branch = branch
        branch_is_placeholder = False
    else:
        resolved_branch , branch_is_placeholder = resolve_branch_for_create(project.path , prompt , wt_id)
    try : 

        base_sha = rev_parse(project.path,base_branch)
        worktree_add(project.path , wt_path , resolved_branch , base_branch )
    except GitError as e :
        raise CliError(str(e)) from e

    record  = Worktree(
        id=wt_id,
        project_id=project_id,
        name=name,
        branch=resolved_branch,
        branch_is_placeholder=branch_is_placeholder,
        base_branch=base_branch,
        base_sha=base_sha,
        created_at=now_iso(),
        pinned_at=None,
        hidden_at=None,
        sort_order=float(now_ms()),
    )
    store.add_worktree(record)
    return record

def remove_worktree_record(store : Store , worktree : Worktree , purge : bool) -> None :
    if purge:
        project = store.get_project(worktree.project_id)
        if project is None:
            raise NotFoundError(f"Project '{worktree.project_id}' not found.")
        try : 
            worktree_remove(
                project.path,
                str(worktree_path(worktree.project_id, worktree.id)),
            )
        except GitError as e:
            raise CliError(str(e)) from e
    store.delete_worktree(worktree.id)

def normalize_worktree_name(raw: str) -> str | None:
    """Trim, cut to the max length, and return None when nothing is left (meaning 'clear')."""
    return raw.strip()[:MAX_WORKTREE_NAME_LEN].strip() or None



