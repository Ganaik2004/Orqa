import typer

from orqa.cli.client import get
from orqa.cli.output import BLUE, DIM, GREEN, RED, RESET, YELLOW, print_json
from orqa.timeutil import now_iso
from orqa.types import LifecycleState

app = typer.Typer(name="summary", help="Summarize sessions by worktree.")


def glyph_for_state(state: LifecycleState) -> str:
    if state is LifecycleState.WORKING:
        return f"{GREEN}●{RESET}"
    if state is LifecycleState.IDLE:
        return f"{DIM}○{RESET}"
    if state is LifecycleState.NOT_STARTED:
        return f"{YELLOW}◐{RESET}"
    if state is LifecycleState.DONE:
        return f"{BLUE}✓{RESET}"
    if state is LifecycleState.EXITED:
        return f"{RED}×{RESET}"
    return f"{DIM}·{RESET}"


def build_summary_json(worktrees: list[dict], sessions: list[dict]) -> dict:
    worktrees_json = []
    for w in worktrees:
        sess = [
            {
                "id": s["id"],
                "isMain": s["isMain"],
                "state": s["state"],
                "type": s["type"],
                "lastTransitionAt": s["lastTransitionAt"],
            }
            for s in sessions
            if s["worktreeId"] == w["id"]
        ]
        worktrees_json.append({"id": w["id"], "branch": w["branch"], "sessions": sess})

    return {"generatedAt": now_iso(), "worktrees": worktrees_json}


@app.callback(invoke_without_command=True)
def summary(
    project: str | None = typer.Option(None, "--project", help="Filter by project id."),
    json: bool = typer.Option(False, "--json", help="Emit a single JSON value."),
) -> None:
    if project is not None:
        worktrees = get("/worktrees", project=project).json()
        sessions = get("/sessions", project=project).json()
    else:
        worktrees = get("/worktrees").json()
        sessions = get("/sessions").json()

    payload = build_summary_json(worktrees, sessions)

    if json:
        print_json(payload)

    if not payload["worktrees"]:
        typer.echo("No worktrees match filter.")
        return

    for w in payload["worktrees"]:
        glyphs = "".join(glyph_for_state(LifecycleState(s["state"])) for s in w["sessions"])
        if not glyphs:
            glyphs = f"{DIM}(none){RESET}"
        count = len(w["sessions"])
        typer.echo(f"{w['id']} [{w['branch']}] · {count} sessions · {glyphs}")
