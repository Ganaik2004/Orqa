from orqa.proc.tmux import Tmux
from orqa.store.store import Store
from orqa.timeutil import now_iso
from orqa.types import Channel , LifecycleState , Session

POLL_INTERVAL_MS = 1_000
IDEL_THRESHOLD_MS = 4_000
CAPTURE_LINES = 20

def should_skip(session : Session) -> bool:
    return ( session.state in (LifecycleState.NOT_STARTED , LifecycleState.DONE , LifecycleState.EXITED)
            or  session.channel is Channel.JSON or not session.use_tmux )


class LifecyclePoller:

    def __init__(self , store : Store , tmux : Tmux) -> None:
        self.store = store
        self.tmux = tmux

    def _all_session(self) -> list[Session]:
        sessions:  list[Session] = []
        for project in self.store.get_all_projects():
            sessions.extend(self.store.get_sessions_for_project(project.id))
        return sessions

    def run_poll_once(self) -> None:
        live_names = self.tmux.list_session_names()
        if live_names is None:
            return 
        for session in self._all_session():
            if should_skip(session):
                continue
            if session.tmux_name not in live_names:
                self._mark_exited(session)

    def _mark_exited(self, session : Session) -> None:
        if session.state in (LifecycleState.DONE, LifecycleState.EXITED) : 
            return 
        self.store.update_session_state(session.id , LifecycleState.EXITED , None , now_iso())

    

    
