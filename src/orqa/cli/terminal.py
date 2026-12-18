"""`orqa terminal ...` — create and manage plain terminal sessions."""

import typer

from orqa.cli.client import get, post
from orqa.cli.common import default_tmux
from orqa.cli.output import die, print_table, success, warn

app = typer.Typer(name="terminal", help="Manage plain terminal sessions.")


@app.command("create")
def create(
    worktree_id: str = typer.Argument(..., help="Worktree id."),
    name: str | None = typer.Option(None, "--name", help="Display name."),
) -> None:
    session = post("/sessions", {"worktreeId": worktree_id, "type": "terminal", "name": name}).json()

    success(f"Created terminal session: {session['name'] or session['id']}")
    print(session["id"])


@app.command("attach")
def attach(session_id: str = typer.Argument(..., help="Session id.")) -> None:
    """Attach stays local: it is your terminal joining the tmux socket, not a daemon job."""
    session = get(f"/sessions/{session_id}").json()
    default_tmux().attach_session(session["tmuxName"])


@app.command("output")
def output(
    session_id: str = typer.Argument(..., help="Session id."),
    lines: int = typer.Option(100, "--lines", help="Number of lines to read."),
) -> None:
    print(get(f"/sessions/{session_id}/output", lines=lines).json()["output"])


@app.command("terminate")
def terminate(session_id: str = typer.Argument(..., help="Session id.")) -> None:
    session = get(f"/sessions/{session_id}").json()
    if session["isMain"]:
        die("Cannot terminate the main session — create another session first.", 2)

    body = post(f"/sessions/{session_id}/terminate").json()

    if body["survived"]:
        warn(f"Tmux session '{session['tmuxName']}' survived the kill — check it manually.")
    success(f"Terminated session: {session_id}")


@app.command("ls")
def ls(worktree: str | None = typer.Option(None, "--worktree", help="Filter by worktree id.")) -> None:
    sessions = get("/sessions").json()
    if worktree is not None:
        sessions = [s for s in sessions if s["worktreeId"] == worktree]

    rows = [[s["id"], s["name"] or "", s["worktreeId"] or "", s["state"]] for s in sessions]
    print_table(["ID", "Name", "Worktree", "State"], rows)
