import typer

from orqa.cli.common import open_store
from orqa.cli.output import DIM, GREEN, RED, RESET, YELLOW, print_json
from orqa.store.store import Store
from orqa.types import LifecycleState

app = typer.Typer(name = "status" , help = "Show session status.")

def state_icon(state: LifecycleState) -> str:
        if state is LifecycleState.IDLE:
            return f"{GREEN}●{RESET}"
        if state in (LifecycleState.WORKING, LifecycleState.NOT_STARTED):
            return f"{YELLOW}●{RESET}"
        if state in (LifecycleState.DONE, LifecycleState.EXITED):
            return f"{RED}●{RESET}"
        return f"{DIM}●{RESET}"


def _all_sessions(store : Store) -> list:
    sessions = []
    for project in store.get_all_projects():
        sessions.extend(store.get_sessions_for_project(project.id))
    return sessions


@app.callback(invoke_without_command=True)
def status(
    project: str | None = typer.Option(None, "--project", help="Filter by project id."),
        json: bool = typer.Option(False, "--json", help="Emit a single JSON value.")
) -> None:
    store = open_store()
    try : 
        sessions = _all_sessions(store)
        if project is not None:
            sessions = [s for s in sessions if s.project_id == project]
    finally:
        store.close()

    if json:
        print_json([s.to_wire() for s in sessions])

    if not sessions:
        typer.echo("No active sessions")
        return

    for s in sessions:
        typer.echo(f"{state_icon(s.state)} {s.id} ({s.state.value})")

    
    
    
