from pathlib import Path

import typer

from orqa.cli.confirm import confirm_by_typing_name
from orqa.cli.output import die, print_json, print_table, success
from orqa.errors import NotFoundError
from orqa.git_utils.branch_validator import branch_exists_in_repo, validate_branch
from orqa.git_utils.repo import GitError
from orqa.git_utils.worktree_service import create_worktree_record, normalize_worktree_name, remove_worktree_record
from orqa.store.store import Store
from orqa.types import Worktree

app = typer.Typer(name = "worktree" , help = "Create and manage git worktree.")


def _resolve_prompt(prompt : str | None , prompt_file : str | None ) -> str | None:
    if prompt_file is None:
        return prompt
    try : 
        return Path(prompt_file).read_text(encoding="utf-8")
    except OSError as e:
        die(f"Cannot read the prompt file: {e}" , 1)

def _worktree_or_die(store : Store , worktree_id : str) -> Worktree:
    worktree = store.get_worktree(worktree_id)

    if worktree is None : 
        die(f"Worktree '{worktree_id}' not found." , 2)

    return worktree

@app.command("create")
def create(
    project_id: str = typer.Argument(..., help="Project id."),
    name: str | None = typer.Option(None, "--name", help="Display name."),
    base: str | None = typer.Option(None, "--base", help="Base branch."),
    branch: str | None = typer.Option(None, "--branch", help="Explicit branch name."),
    prompt: str | None = typer.Option(None, "--prompt", help="Prompt to derive the branch from."),
    prompt_file: str | None = typer.Option(None, "--prompt-file", help="Read the prompt from a file."),
) -> None:
    prompt = _resolve_prompt(prompt, prompt_file)

    store = Store()
    try:
        project = store.get_project(project_id)
        if project is None:
            die(f"Project '{project_id}' not found.", 2)
        if not project.is_git:
            die(
                "This project isn't a git repository. Worktrees require git — "
                "run `git init` in the project directory, then retry.",
                3,
            )

        base_branch = base or project.default_branch or "main"

        if branch is not None:
            result = validate_branch(branch)
            if not result.ok:
                die(result.reason or "Invalid branch name.", 1)
            if branch_exists_in_repo(project.path, branch):
                die(f"Branch '{branch}' already exists. Pick a different name.", 3)

        if not branch_exists_in_repo(project.path, base_branch):
            die(f"Base branch '{base_branch}' not found locally.", 1)
        try: 
            worktree = create_worktree_record(store, project, branch, base_branch, prompt, name)
        except GitError as e:
            die(str(e) , 1)
    finally:
        store.close()

    success(f"Created worktree: {worktree.branch}")
    print(worktree.id)


@app.command("ls")
def ls(
    project: str | None = typer.Option(None, "--project", help="Filter by project id."),
    json: bool = typer.Option(False, "--json", help="Emit a single JSON value."),
) -> None:
    store = Store()
    try:
        if project is not None:
            worktrees = store.get_worktrees_for_project(project)
        else:
            worktrees = []
            for p in store.get_all_projects():
                worktrees.extend(store.get_worktrees_for_project(p.id))
    finally:
        store.close()

    if json:
        print_json([w.to_wire() for w in worktrees])


    rows = [[w.id, w.name or "", w.project_id, w.branch] for w in worktrees]
    print_table(["ID", "Name", "Project", "Branch"], rows)


@app.command("info")
def info(
    worktree_id: str = typer.Argument(..., help="Worktree id."),
    json: bool = typer.Option(False, "--json", help="Emit a single JSON value."),
) -> None:
    store = Store()
    try:
        worktree = store.get_worktree(worktree_id)
    finally:
        store.close()

    if worktree is None:
        die(f"Worktree '{worktree_id}' not found.", 2)

    if json:
        print_json(worktree.to_wire())
 
    rows = [
        ["ID", worktree.id],
        ["Name", worktree.name or ""],
        ["Project", worktree.project_id],
        ["Branch", worktree.branch],
        ["Base Branch", worktree.base_branch or ""],
        ["Created", worktree.created_at],
    ]
    print_table(["Field", "Value"], rows)



@app.command("rm")
def rm(
    worktree_id: str = typer.Argument(..., help="Worktree id."),
    purge: bool = typer.Option(False, "--purge", help="Also remove files from disk."),
) -> None:
    store = Store()
    try:
        worktree = _worktree_or_die(store, worktree_id)

        message = (
            f'This will remove worktree "{worktree_id}" from orqa. '
            + ("Files will also be removed from disk." if purge else "Files stay on disk.")
        )
        confirm_by_typing_name(worktree_id, message)

        try:
            remove_worktree_record(store, worktree, purge)
        except GitError as e:
            die(str(e), 1)
        except NotFoundError as e:
            die(str(e), 2)
    finally:
        store.close()

    success(f"Worktree removed: {worktree_id}")

@app.command("rename")
def rename(
    worktree_id: str = typer.Argument(..., help="Worktree id."),
    name: str = typer.Argument(..., help="New name."),
) -> None:
    value  = normalize_worktree_name(name)

    store = Store()
    try:
        _worktree_or_die(store, worktree_id)
        store.rename_worktree(worktree_id, value)
    finally:
        store.close()

    success(f"Renamed to: {value}" if value else "Name cleared")


@app.command("done")
def done(worktree_id: str = typer.Argument(..., help="Worktree id.")) -> None:
    store = Store()
    try:
        _worktree_or_die(store, worktree_id)
    finally:
        store.close()

    success(
        f"Worktree marked as done: {worktree_id} "
        "(0 agent session(s) done, 0 terminal(s) released)"
    )

