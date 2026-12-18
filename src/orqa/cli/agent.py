"""`orqa agent ...` — create and drive AI agent sessions."""

import time
from pathlib import Path

import typer

from orqa.cli.client import get, post
from orqa.cli.common import default_tmux
from orqa.cli.output import die, print_json, print_table, success, warn
from orqa.types import Channel

app = typer.Typer(name="agent", help="Manage AI agent sessions.")

SETTLE_STATES = ("idle", "waiting_for_human")
SETTLE_POLL_S = 0.5
SPAWN_TIMEOUT_S = 30.0  # spawn waits for the plugin's ready signal (15 s fallback) + tmux startup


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


def _wait_settled(session_id: str, timeout_ms: int) -> bool:
    """Poll the session until it settles (idle / waiting_for_human) or the timeout runs out."""
    deadline = time.monotonic() + timeout_ms / 1000
    while time.monotonic() < deadline:
        state = get(f"/sessions/{session_id}").json()["state"]
        if state in SETTLE_STATES:
            return True
        time.sleep(SETTLE_POLL_S)
    return False


@app.command("create")
def create(
    worktree_id: str = typer.Argument(..., help="Worktree id."),
    prompt: str | None = typer.Option(None, "--prompt", help="Initial task for the agent."),
    prompt_file: str | None = typer.Option(None, "--prompt-file", help="Read the prompt from a file."),
    name: str | None = typer.Option(None, "--name", help="Display name."),
    mode: str | None = typer.Option(None, "--mode", help="Mode id."),
    model: str | None = typer.Option(None, "--model", help="Model override."),
    channel: str = typer.Option("tmux", "--channel", help="Channel: tmux or json."),
) -> None:
    prompt = _resolve_prompt(prompt, prompt_file)
    channel_enum = _parse_channel(channel)

    body = post(
        "/sessions",
        {
            "worktreeId": worktree_id,
            "type": "agent",
            "prompt": prompt,
            "name": name,
            "mode": mode,
            "model": model,
            "channel": channel_enum.value,
        },
        timeout=SPAWN_TIMEOUT_S,
    ).json()

    if body.get("readySignal") and not body["ready"]:
        warn(f"Agent '{body['id']}' did not signal ready within the timeout.")

    success(f"Created agent session: {body['name'] or body['id']}")
    print(body["id"])


@app.command("send")
def send(
    session_id: str = typer.Argument(..., help="Session id."),
    message: str = typer.Argument(..., help="Message to deliver."),
    wait: bool = typer.Option(False, "--wait", help="Block until the agent settles again."),
    timeout: int = typer.Option(60_000, "--timeout", help="Milliseconds to wait (with --wait)."),
    queue: bool = typer.Option(False, "--queue", help="Accepted for parity; no effect on tmux."),
) -> None:
    post(f"/sessions/{session_id}/send", {"data": message})

    if wait:
        if not _wait_settled(session_id, timeout):
            warn("The agent did not signal ready within the timeout.")
        print(get(f"/sessions/{session_id}/output", lines=50).json()["output"])


@app.command("output")
def output(
    session_id: str = typer.Argument(..., help="Session id."),
    lines: int = typer.Option(100, "--lines", help="Number of lines to read."),
) -> None:
    print(get(f"/sessions/{session_id}/output", lines=lines).json()["output"])


@app.command("attach")
def attach(session_id: str = typer.Argument(..., help="Session id.")) -> None:
    """Attach stays local: it is your terminal joining the tmux socket, not a daemon job."""
    session = get(f"/sessions/{session_id}").json()
    default_tmux().attach_session(session["tmuxName"])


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
def ls(
    worktree: str | None = typer.Option(None, "--worktree", help="Filter by worktree id."),
    json: bool = typer.Option(False, "--json", help="Emit a single JSON value."),
) -> None:
    sessions = get("/sessions").json()
    if worktree is not None:
        sessions = [s for s in sessions if s["worktreeId"] == worktree]

    if json:
        print_json(sessions)

    rows = [[s["id"], s["name"] or "", s["worktreeId"] or "", s["type"], s["state"]] for s in sessions]
    print_table(["ID", "Name", "Worktree", "Type", "State"], rows)


@app.command("info")
def info(
    session_id: str = typer.Argument(..., help="Session id."),
    json: bool = typer.Option(False, "--json", help="Emit a single JSON value."),
) -> None:
    session = get(f"/sessions/{session_id}").json()

    if json:
        print_json(session)

    rows = [
        ["ID", session["id"]],
        ["Name", session["name"] or ""],
        ["Worktree", session["worktreeId"] or ""],
        ["Type", session["type"]],
        ["State", session["state"]],
        ["Tmux", session["tmuxName"]],
    ]
    print_table(["Field", "Value"], rows)


@app.command("rename")
def rename(
    session_id: str = typer.Argument(..., help="Session id."),
    name: str = typer.Argument(..., help="New display name."),
) -> None:
    post(f"/sessions/{session_id}/rename", {"name": name})
    success(f"Renamed session: {session_id}")
