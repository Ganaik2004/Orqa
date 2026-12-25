import hashlib
import threading
from dataclasses import dataclass

from orqa.daemon.events import EventBus, ServerEvent
from orqa.proc.tmux import CapturePaneOptions, Tmux, TmuxError
from orqa.store.store import Store
from orqa.timeutil import now_iso, now_ms
from orqa.types import Channel, LifecycleState, Session

POLL_INTERVAL_MS = 1_000
IDLE_THRESHOLD_MS = 4_000
CAPTURE_LINES = 20

def should_skip(session : Session) -> bool:
    return ( session.state in (LifecycleState.NOT_STARTED , LifecycleState.DONE , LifecycleState.EXITED)
            or  session.channel is Channel.JSON or not session.use_tmux )

@dataclass
class IdleTrack:
    hash : bytes
    stable_since_ms : int
    ever_worked : bool = True

def sha1_of(text : str) -> bytes:
    return hashlib.sha1(text.encode("utf-8")).digest()

class LifecyclePoller:

    def __init__(self , store : Store , tmux : Tmux , * , now_ms_fn = now_ms , bus : EventBus | None = None) -> None:
        self.store = store
        self.tmux = tmux
        self.now_ms_fn = now_ms_fn
        self.bus = bus
        self.tracks : dict[str , IdleTrack] = {}

    def _all_session(self) -> list[Session]:
        sessions:  list[Session] = []
        for project in self.store.get_all_projects():
            sessions.extend(self.store.get_sessions_for_project(project.id))
        return sessions

    def run_poll_once(self) -> None:
        live_names = self.tmux.list_session_names()
        if live_names is None:
            return

        now = self.now_ms_fn()

        for session in self._all_session():
            if should_skip(session):
                continue
            if session.tmux_name not in live_names:
                self.tracks.pop(session.tmux_name, None)
                self._mark_exited(session)
                continue

            captured = self._capture(session.tmux_name)
            new_state = self._advance_track(session, sha1_of(captured), now)
            if new_state is not None:
                self._set_state(session, new_state)

    def _mark_exited(self, session : Session) -> None:
        if session.state in (LifecycleState.DONE, LifecycleState.EXITED) : 
            return 
        self.store.update_session_state(session.id , LifecycleState.EXITED , None , now_iso())
        self._publish_state(session.id , LifecycleState.EXITED)

    def clear_idle_tracking(self,tmux_name : str) -> None:
        self.tracks.pop(tmux_name , None)

    def _publish_state(self , session_id : str , state : LifecycleState) -> None:
        if self.bus is None:
            return
        self.bus.publish(ServerEvent(type = "session:state" , payload = {"sessionId" : session_id , "state" : state.value}))

    def _capture(self , tmux_name : str) -> str:
        try:
            return self.tmux.capture_pane(tmux_name,CapturePaneOptions(lines = CAPTURE_LINES))
        except TmuxError:
            return ""

    def _advance_track(self, session : Session , new_hash : bytes , now : int) -> LifecycleState | None :
        track = self.tracks.get(session.tmux_name)
        if track is None:
            self.tracks[session.tmux_name] = IdleTrack(hash = new_hash , stable_since_ms = now)
            return None

        if track.hash != new_hash:
            track.hash = new_hash
            track.stable_since_ms = now
            if session.state is LifecycleState.WAITING_FOR_HUMAN:
                return LifecycleState.WORKING
            return None

        stable_age = now - track.stable_since_ms
        if stable_age >= IDLE_THRESHOLD_MS and session.state is not LifecycleState.WAITING_FOR_HUMAN:
            return LifecycleState.WAITING_FOR_HUMAN
        return None

    def _set_state(self,session : Session , new_state : LifecycleState) -> None:
        if session.state is new_state:
            return 

        self.store.update_session_state(session.id , new_state , None , now_iso())
        self._publish_state(session.id , new_state)



    
        

class LifecycleLoop:
    def __init__(self, poller: LifecyclePoller, *, interval_ms: float = POLL_INTERVAL_MS) -> None:
        self.poller = poller
        self.interval_ms = interval_ms
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        if self._thread is not None:
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, name="orqa-lifecycle", daemon=True)
        self._thread.start()

    def _run(self) -> None:
        while not self._stop.is_set():
            self.poller.run_poll_once()
            self._stop.wait(self.interval_ms / 1000)

    def stop(self, *, timeout: float = 5.0) -> None:
        if self._thread is None:
            return
        self._stop.set()
        self._thread.join(timeout=timeout)
        self._thread = None

    
