from pathlib import Path

import typer

from orqa.cli.client import delete, get, post
from orqa.cli.confirm import confirm_by_typing_name
from orqa.cli.output import die, print_json, print_table, success

app = typer.Typer(name="worktree", help="Create and manage git worktrees.")


def _resolve_prompt(prompt: str | None, prompt_file: str | None) -> str | None:
    if prompt_file is None:
        return prompt
    try:
        return Path(prompt_file).read_text(encoding="utf-8")
    except OSError as e:
        die(f"Cannot read the prompt file: {e}", 1)


@app.command("create")
def create(
    project_id: str = typer.Argument(..., help="Project id."),
    name: str | None = typer.Option(None, "--name", help="Display name."),
    base: str | None = typer.Option(None, "--base", help="Base branch."),
    branch: str | None = typer.Option(None, "--branch", help="Explicit branch name."),
    prompt: str | None = typer.Option(None, "--prompt", help="Prompt to derive the branch from."),
    prompt_file: str | None = typer.Option(None, "--prompt-file", help="Read the prompt from a file."),
    mode: str | None = typer.Option(None, "--mode", help="Mode id (accepted for parity)."),
) -> None:
    prompt = _resolve_prompt(prompt, prompt_file)

    worktree = post(
        "/worktrees",
        {"projectId": project_id, "name": name, "base": base, "branch": branch, "prompt": prompt},
    ).json()

    success(f"Created worktree: {worktree['branch']}")
    print(worktree["id"])


@app.command("ls")
def ls(
    project: str | None = typer.Option(None, "--project", help="Filter by project id."),
    json: bool = typer.Option(False, "--json", help="Emit a single JSON value."),
) -> None:
    if project is not None:
        worktrees = get("/worktrees", project=project).json()
    else:
        worktrees = get("/worktrees").json()

    if json:
        print_json(worktrees)

    rows = [[w["id"], w.get("name") or "", w["projectId"], w["branch"]] for w in worktrees]
    print_table(["ID", "Name", "Project", "Branch"], rows)


@app.command("info")
def info(
    worktree_id: str = typer.Argument(..., help="Worktree id."),
    json: bool = typer.Option(False, "--json", help="Emit a single JSON value."),
) -> None:
    worktree = get(f"/worktrees/{worktree_id}").json()

    if json:
        print_json(worktree)

    rows = [
        ["ID", worktree["id"]],
        ["Name", worktree.get("name") or ""],
        ["Project", worktree["projectId"]],
        ["Branch", worktree["branch"]],
        ["Base Branch", worktree.get("baseBranch") or ""],
        ["Created", worktree["createdAt"]],
    ]
    print_table(["Field", "Value"], rows)


@app.command("rm")
def rm(
    worktree_id: str = typer.Argument(..., help="Worktree id."),
    purge: bool = typer.Option(False, "--purge", help="Also remove files from disk."),
) -> None:
    get(f"/worktrees/{worktree_id}")  # unknown id -> the client dies with 2 before we prompt

    message = (
        f'This will remove worktree "{worktree_id}" from orqa. '
        + ("Files will also be removed from disk." if purge else "Files stay on disk.")
    )
    confirm_by_typing_name(worktree_id, message)

    delete(f"/worktrees/{worktree_id}", purge=purge)
    success(f"Worktree removed: {worktree_id}")


@app.command("rename")
def rename(
    worktree_id: str = typer.Argument(..., help="Worktree id."),
    name: str = typer.Argument(..., help="New name."),
) -> None:
    body = post(f"/worktrees/{worktree_id}/rename", {"name": name}).json()
    success(f"Renamed to: {body['name']}" if body["name"] else "Name cleared")


@app.command("done")
def done(worktree_id: str = typer.Argument(..., help="Worktree id.")) -> None:
    body = post(f"/worktrees/{worktree_id}/done").json()
    success(
        f"Worktree marked as done: {worktree_id} "
        f"({body['updated']} agent session(s) done, {body['terminalsReleased']} terminal(s) released)"
    )
