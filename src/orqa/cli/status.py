import typer

from orqa.cli.client import get
from orqa.cli.output import DIM, GREEN, RED, RESET, YELLOW, print_json
from orqa.types import LifecycleState

app = typer.Typer(name="status", help="Show session status.")


def state_icon(state: LifecycleState) -> str:
    if state is LifecycleState.IDLE:
        return f"{GREEN}●{RESET}"
    if state in (LifecycleState.WORKING, LifecycleState.NOT_STARTED):
        return f"{YELLOW}●{RESET}"
    if state in (LifecycleState.DONE, LifecycleState.EXITED):
        return f"{RED}●{RESET}"
    return f"{DIM}●{RESET}"


@app.callback(invoke_without_command=True)
def status(
    project: str | None = typer.Option(None, "--project", help="Filter by project id."),
    json: bool = typer.Option(False, "--json", help="Emit a single JSON value."),
) -> None:
    if project is not None:
        sessions = get("/sessions", project=project).json()
    else:
        sessions = get("/sessions").json()

    if json:
        print_json(sessions)

    if not sessions:
        typer.echo("No active sessions")
        return

    for s in sessions:
        typer.echo(f"{state_icon(LifecycleState(s['state']))} {s['id']} ({s['state']})")
