"""`orqa agent ...` — create and drive AI agent sessions."""

from pathlib import Path

import typer

from orqa.agents.modes import resolve_mode
from orqa.agents.prompt_builder import build_prompt
from orqa.agents.registry import resolve_plugin
from orqa.agents.session_service import (
    SpawnOptions,
    create_session,
    get_output,
    send_and_wait,
    send_message,
    spawn_session,
    terminate_session,
)
from orqa.cli.common import default_tmux, open_store, session_or_die, worktree_or_die
from orqa.cli.output import die, print_json, print_table, success, warn
from orqa.git_utils.worktree_service import worktree_path
from orqa.proc.tmux import Tmux
from orqa.store.store import Store
from orqa.timeutil import now_iso
from orqa.types import Channel, LifecycleState, Session, SessionNameSource, SessionType

app = typer.Typer(name="agent", help="Manage AI agent sessions.")

def _resolve_prompt(prompt: str | None, prompt_file: str | None) -> str | None:
    if prompt_file is None:
        return prompt
    try:
        return Path(prompt_file).read_text(encoding="utf-8")
    except OSError as e:
        die(f"Cannot read the prompt file: {e}", 1)


def _parse_channel(raw: str) -> Channel:
    try:
        return Channel(raw)
    except ValueError:
        die(f"Unknown channel '{raw}' (use tmux or json).", 1)


def create_agent(
    store: Store,
    tmux: Tmux,
    *,
    worktree_id: str,
    prompt: str | None,
    name: str | None,
    channel: Channel,
    model: str | None,
    mode : str | None = None ,
) -> Session:
    """Create + spawn one subagent session (the injectable core of `agent create`)."""
    worktree = worktree_or_die(store, worktree_id)
    project = store.get_project(worktree.project_id)
    if project is None:
        die(f"Project '{worktree.project_id}' not found.", 2)

    mode_obj = None
    if mode is not None:
        mode_obj = resolve_mode(mode)
        if mode_obj is None:
            die(f"Mode '{mode}' not found. Run 'orqa mode ls' to see available  modes." , 2)
    
    siblings = store.get_sessions_for_worktree(worktree_id)
    built = build_prompt(
        project=project, 
        worktree=worktree,
        mode_context=mode_obj.context if mode_obj else None,
        user_prompt=prompt,
        sibling_sessions=siblings
    )
    plugin = resolve_plugin("command-code")  # Phase 3: every agent is Command Code
    session = create_session(
        store,
        project_id=project.id,
        worktree_id=worktree_id,
        session_type=SessionType.AGENT,
        is_main=False,
        channel=channel,
        plugin=plugin,
        prompt=prompt,
        name=name,
        mode_id= mode_obj.id if mode_obj else None,
        model=model,
    )
    result = spawn_session(
        SpawnOptions(
            tmux=tmux,
            session=session,
            plugin=plugin,
            cwd=worktree_path(project.id, worktree_id),
            system_prompt=built.system_prompt,
            task_prompt=built.task_prompt,
            model=model,
        )
    )

    ready = plugin.get_ready_signal()
    if  ready.sentinel is not None and not result.ready:
        warn(f"Agent '{session.id}' did not signal ready within the timeout.")

    store.update_session_state(session.id, LifecycleState.WORKING, None,now_iso())
    return session


@app.command("create")
def create(
    worktree_id: str = typer.Argument(..., help="Worktree id."),
    prompt: str | None = typer.Option(None, "--prompt", help="Initial task for the agent."),
    prompt_file: str | None = typer.Option(None, "--prompt-file", help="Read the prompt from a file."),
    name: str | None = typer.Option(None, "--name", help="Display name."),
    mode: str | None = typer.Option(None, "--mode", help="Mode id (accepted, optional in Phase 3)."),
    model: str | None = typer.Option(None, "--model", help="Model override."),
    channel: str = typer.Option("tmux", "--channel", help="Channel: tmux or json."),
) -> None:
    prompt = _resolve_prompt(prompt, prompt_file)
    channel_enum = _parse_channel(channel)

    store = open_store()
    try:
        session = create_agent(
            store,
            default_tmux(),
            worktree_id=worktree_id,
            prompt=prompt,
            name=name,
            channel=channel_enum,
            model=model,
            mode = mode
        )
    finally:
        store.close()

    success(f"Created agent session: {session.name or session.id}")
    print(session.id)


@app.command("send")
def send(
    session_id: str = typer.Argument(..., help="Session id."),
    message: str = typer.Argument(..., help="Message to deliver."),
    wait: bool = typer.Option(False, "--wait", help="Block until the agent is ready again."),
    timeout: int = typer.Option(60_000, "--timeout", help="Milliseconds to wait (with --wait)."),
    queue: bool = typer.Option(False, "--queue", help="Accepted for parity; no effect on tmux."),
) -> None:
    store = open_store()
    try:
        session = session_or_die(store, session_id)
        plugin = resolve_plugin("command-code")
        tmux = default_tmux()
        if wait:
            ready = send_and_wait(tmux, session, plugin, message, timeout_ms=timeout)
            if not ready:
                warn("The agent did not signal ready within the timeout.")
            print(get_output(tmux, session))
        else:
            send_message(tmux, session, message)
    finally:
        store.close()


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


@app.command("attach")
def attach(session_id: str = typer.Argument(..., help="Session id.")) -> None:
    store = open_store()
    try:
        session = session_or_die(store, session_id)
    finally:
        store.close()
    default_tmux().attach_session(session.tmux_name)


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
def ls(
    worktree: str | None = typer.Option(None, "--worktree", help="Filter by worktree id."),
    json: bool = typer.Option(False, "--json", help="Emit a single JSON value."),
) -> None:
    store = open_store()
    try:
        if worktree is not None:
            sessions = store.get_sessions_for_worktree(worktree)
        else:
            sessions = []
            for p in store.get_all_projects():
                sessions.extend(store.get_sessions_for_project(p.id))
    finally:
        store.close()

    if json:
        print_json([s.to_wire() for s in sessions])

    rows = [[s.id, s.name or "", s.worktree_id or "", s.type.value, s.state.value] for s in sessions]
    print_table(["ID", "Name", "Worktree", "Type", "State"], rows)


@app.command("info")
def info(
    session_id: str = typer.Argument(..., help="Session id."),
    json: bool = typer.Option(False, "--json", help="Emit a single JSON value."),
) -> None:
    store = open_store()
    try:
        session = store.get_session(session_id)
    finally:
        store.close()

    if session is None:
        die(f"Session '{session_id}' not found.", 2)

    if json:
        print_json(session.to_wire())

    rows = [
        ["ID", session.id],
        ["Name", session.name or ""],
        ["Worktree", session.worktree_id or ""],
        ["Type", session.type.value],
        ["State", session.state.value],
        ["Tmux", session.tmux_name],
    ]
    print_table(["Field", "Value"], rows)


@app.command("rename")
def rename(
    session_id: str = typer.Argument(..., help="Session id."),
    name: str = typer.Argument(..., help="New display name."),
) -> None:
    store = open_store()
    try:
        session_or_die(store, session_id)
        # USER, never the default None — the store's default CLEARS nameSource.
        store.rename_session(session_id, name, SessionNameSource.USER)
    finally:
        store.close()
    success(f"Renamed session: {session_id}")