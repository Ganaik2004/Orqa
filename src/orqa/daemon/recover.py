from orqa.proc.tmux import Tmux
from orqa.store.store import Store
from orqa.timeutil import now_iso
from orqa.types import LifecycleState

RECOVERED_WORKING = "recovered-from-not-started"
RECOVERED_EXITED = "daemon-restart-during-spawn"

def recover_not_started_sessions(store : Store , tmux : Tmux) -> None:
    live = tmux.list_session_names()
    if live is None:
        return 

    for project in store.get_all_projects():
        for session in store.get_sessions_for_project(project.id):
            if session.state is not LifecycleState.NOT_STARTED:
                continue
            if not session.use_tmux:
                continue
            if session.tmux_name in live:
                store.update_session_state(session.id , LifecycleState.WORKING , RECOVERED_WORKING , now_iso())
            else:
                store.update_session_state(
                    session.id , LifecycleState.EXITED , RECOVERED_EXITED , now_iso()
                )