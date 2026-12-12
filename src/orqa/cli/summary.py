import typer

from orqa.cli.common import open_store
from orqa.cli.output import BLUE, DIM, GREEN, RED, RESET, YELLOW, print_json
from orqa.timeutil import now_iso
from orqa.types import LifecycleState, Session, Worktree

app = typer.Typer(name = "summary" , help = "Summarize sessions by worktree.")

def glyph_for_state(state : LifecycleState) -> str:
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


def build_summary_json(worktree : list[Worktree] , sessions: list[Session]) -> dict:
    worktrees_json = []
    for w in worktree:
        sess =  [ {
            "id": s.id,
            "isMain": s.is_main,
            "state": s.state.value,
            "type": s.type.value,
            "lastTransitionAt": s.last_transition_at,
          }  for s in sessions if s.worktree_id == w.id ]

        worktrees_json.append({"id" : w.id , "branch" : w.branch , "sessions" : sess})

    return {"generatedAt": now_iso() , "worktrees" : worktrees_json}


@app.callback(invoke_without_command=True)
def summary(
    project : str | None = typer.Option(None, "--project", help="Filter by project id."),
    json: bool = typer.Option(False, "--json", help="Emit a single JSON value."), ) -> None:

    store = open_store()
    try : 
        worktrees = []
        sessions = []

        for p in store.get_all_projects():
            if project is not None and p.id != project:
                continue
            worktrees.extend(store.get_worktrees_for_project(p.id))
            sessions.extend(store.get_sessions_for_project(p.id))
    finally:
        store.close()


    payload = build_summary_json(worktrees , sessions)

    if json:
        print_json(payload)

    if not payload["worktrees"]:
        typer.echo("No worktrees match filter.")
        return

    for w in payload['worktrees']:
        glyphs = "".join(glyph_for_state(LifecycleState(s["state"])) for s in w["sessions"]) 
        if not glyphs:
            glyphs = f"{DIM}(none){RESET}"
        count = len(w["sessions"])
        typer.echo(f"{w['id']} [{w['branch']}] · {count} sessions · {glyphs}")


    





