"""`orqa terminal ...` — create and manage plain terminal sessions."""

import typer

from orqa.agents.registry import resolve_plugin
from orqa.agents.session_service import create_session, get_output, spawn_terminal, terminate_session
from orqa.cli.common import default_tmux, open_store, session_or_die, worktree_or_die
from orqa.cli.output import die, print_table, success, warn
from orqa.git_utils.worktree_service import worktree_path
from orqa.timeutil import now_iso
from orqa.types import Channel, LifecycleState, SessionType

app = typer.Typer(name="terminal", help="Manage plain terminal sessions.")


@app.command("create")
def create(
    worktree_id: str = typer.Argument(..., help="Worktree id."),
    name: str | None = typer.Option(None, "--name", help="Display name."),
) -> None:
    store = open_store()
    try:
        worktree = worktree_or_die(store, worktree_id)
        project = store.get_project(worktree.project_id)
        if project is None:
            die(f"Project '{worktree.project_id}' not found.", 2)

        plugin = resolve_plugin("command-code")  # channel default only
        session = create_session(
            store,
            project_id=project.id,
            worktree_id=worktree_id,
            session_type=SessionType.TERMINAL,
            is_main=False,
            channel=Channel.TMUX,
            plugin=plugin,
            name=name,
        )
        spawn_terminal(default_tmux(), session, worktree_path(project.id, worktree_id))
        store.update_session_state(session.id, LifecycleState.WORKING, None, now_iso())
    finally:
        store.close()

    success(f"Created terminal session: {session.name or session.id}")
    print(session.id)


@app.command("attach")
def attach(session_id: str = typer.Argument(..., help="Session id.")) -> None:
    store = open_store()
    try:
        session = session_or_die(store, session_id)
    finally:
        store.close()
    default_tmux().attach_session(session.tmux_name)


@app.command("output")
def output(
    session_id: str = typer.Argument(..., help="Session id."),
    lines: int = typer.Option(100, "--lines", help="Number of lines to read."),
) -> None:
    store = open_store()
    try:
        session = session_or_die(store, session_id)
        out = get_output(default_tmux(), session, lines)
    finally:
        store.close()
    print(out)


@app.command("terminate")
def terminate(session_id: str = typer.Argument(..., help="Session id.")) -> None:
    store = open_store()
    try:
        session = session_or_die(store, session_id)
        if session.is_main:
            die("Cannot terminate the main session — create another session first.", 2)
        survived = terminate_session(store, default_tmux(), session)
    finally:
        store.close()

    if survived:
        warn(f"Tmux session '{session.tmux_name}' survived the kill — check it manually.")
    success(f"Terminated session: {session_id}")


@app.command("ls")
def ls(worktree: str | None = typer.Option(None, "--worktree", help="Filter by worktree id.")) -> None:
    store = open_store()
    try:
        sessions = store.get_sessions_for_worktree(worktree) if worktree is not None else []
        if worktree is None:
            for p in store.get_all_projects():
                sessions.extend(store.get_sessions_for_project(p.id))
    finally:
        store.close()

    rows = [[s.id, s.name or "", s.worktree_id or "", s.state.value] for s in sessions]
    print_table(["ID", "Name", "Worktree", "State"], rows)

