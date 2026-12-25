import asyncio
import time
import uuid
from pathlib import Path

import pytest

from orqa.daemon.events import EventBus
from orqa.daemon.lifecycle import IDLE_THRESHOLD_MS, LifecycleLoop, LifecyclePoller, should_skip
from orqa.proc.tmux import NewSessionOptions, Tmux
from orqa.store.store import Store
from orqa.types import Channel, LifecycleState, Session, SessionType


@pytest.fixture
def tmux():
    t = Tmux.with_socket(f"orqa-life-{uuid.uuid4().hex[:8]}")
    yield t
    t.kill_server()


@pytest.fixture
def store(tmp_path):
    s = Store(db_path=tmp_path / "t.db")
    s.conn.execute(
        "INSERT INTO projects "
        "(id, absolutePath, prefix, isGit, defaultBranch, createdAt, hidden, directSessionSeq, nextWorktreeNum) "
        "VALUES (?, ?, ?, ?, ?, ?, 0, 0, 1)",
        ("p1", "/tmp/x", "px", 1, "main", "2024-01-01T00:00:00.000Z"),
    )
    s.conn.execute(
        "INSERT INTO worktrees "
        "(id, projectId, name, branch, baseBranch, baseSha, createdAt, pinnedAt, hiddenAt, sortOrder, terminalSeq, agentSeq, branchIsPlaceholder) "
        "VALUES (?, ?, NULL, 'main', 'main', 'abc', '2024-01-01T00:00:00.000Z', NULL, NULL, 1.0, 0, 0, 0)",
        ("ma-1", "p1"),
    )
    s.conn.commit()
    yield s
    s.close()


def _session(state=LifecycleState.WORKING, sid="ma-1-a-00112233",
**overrides):
    base = dict(
        id=sid,
        worktree_id="ma-1",
        project_id="p1",
        is_main=False,
        sort_order=1.0,
        type=SessionType.AGENT,
        name="Agent 1",
        tmux_name=f"orqa-{sid}",
        use_tmux=True,
        channel=Channel.TMUX,
        state=state,
        last_transition_at="2024-01-01T00:00:00.000Z",
    )
    base.update(overrides)
    return Session(**base)


def _state_of(store, sid):
    got = store.get_session(sid)
    assert got is not None
    return got.state


def test_should_skip_terminal_states():
    assert should_skip(_session(LifecycleState.NOT_STARTED)) is True
    assert should_skip(_session(LifecycleState.DONE)) is True
    assert should_skip(_session(LifecycleState.EXITED)) is True
    assert should_skip(_session(LifecycleState.WORKING)) is False


def test_should_skip_json_channel():
    assert should_skip(_session(channel=Channel.JSON)) is True


def test_should_skip_non_tmux():
    assert should_skip(_session(use_tmux=False)) is True



def test_poll_once_marks_pane_gone_exited(store, tmux):
    store.add_session(_session())
    poller = LifecyclePoller(store, tmux)
    poller.run_poll_once()
    assert _state_of(store, "ma-1-a-00112233") is LifecycleState.EXITED


def test_poll_once_skips_tick_on_unknown_list_error(store, tmux,
monkeypatch):
    store.add_session(_session())
    monkeypatch.setattr(tmux, "list_session_names", lambda: None)
    poller = LifecyclePoller(store, tmux)
    poller.run_poll_once()
    assert _state_of(store, "ma-1-a-00112233") is LifecycleState.WORKING


def test_poll_once_uses_one_snapshot_per_tick(store, tmux, monkeypatch):
    store.add_session(_session())
    calls = []

    def spy():
        calls.append(1)
        return set()

    monkeypatch.setattr(tmux, "list_session_names", spy)
    LifecyclePoller(store, tmux).run_poll_once()
    assert len(calls) == 1

class FakeClock:
    def __init__(self, start: int = 1_000_000):
        self.value = start

    def __call__(self) -> int:
        return self.value

    def advance(self, ms: int) -> None:
        self.value += ms



def test_poll_once_idle_stable_becomes_waiting_for_human(store, tmux):
    store.add_session(_session())
    tmux.new_session(
        NewSessionOptions(
            name="orqa-ma-1-a-00112233",
            cwd=Path("/tmp"),
            env={},
            command=["sh", "-c", "sleep 30"],
        )
    )
    clock = FakeClock()
    poller = LifecyclePoller(store, tmux, now_ms_fn=clock)

    poller.run_poll_once()
    assert _state_of(store, "ma-1-a-00112233") is LifecycleState.WORKING

    clock.advance(IDLE_THRESHOLD_MS + 1)
    poller.run_poll_once()
    assert _state_of(store, "ma-1-a-00112233") is LifecycleState.WAITING_FOR_HUMAN

def test_poll_once_hash_change_while_waiting_becomes_working(store, tmux):
    store.add_session(_session(LifecycleState.WAITING_FOR_HUMAN))
    tmux.new_session(
        NewSessionOptions(
            name="orqa-ma-1-a-00112233",
            cwd=Path("/tmp"),
            env={},
            command=["sh", "-c", "echo start; sleep 0.5; echo changed; sleep 30"],
        )
    )
    time.sleep(0.2)
    clock = FakeClock()
    poller = LifecyclePoller(store, tmux, now_ms_fn=clock)

    poller.run_poll_once()
    assert _state_of(store, "ma-1-a-00112233") is LifecycleState.WAITING_FOR_HUMAN

    time.sleep(0.6)
    clock.advance(10_000)
    poller.run_poll_once()
    assert _state_of(store, "ma-1-a-00112233") is LifecycleState.WORKING



def test_mark_exited_is_idempotent_for_done(store, tmux):
    store.add_session(_session(LifecycleState.DONE))
    poller = LifecyclePoller(store, tmux)
    poller.run_poll_once()
    assert _state_of(store, "ma-1-a-00112233") is LifecycleState.DONE

class CountingPoller:
    def __init__(self):
        self.calls = 0

    def run_poll_once(self):
        self.calls += 1


def _wait_until(predicate, timeout=5.0):
    deadline = time.monotonic() + timeout
    while not predicate():
        assert time.monotonic() < deadline, "condition not met in time"
        time.sleep(0.01)


def test_loop_ticks_repeatedly_on_its_own():
    poller = CountingPoller()
    loop = LifecycleLoop(poller, interval_ms=20)
    loop.start()
    _wait_until(lambda: poller.calls >= 3)
    loop.stop()
    assert poller.calls >= 3


def test_loop_stop_stops_the_ticks():
    poller = CountingPoller()
    loop = LifecycleLoop(poller, interval_ms=20)
    loop.start()
    _wait_until(lambda: poller.calls >= 2)
    loop.stop()
    calls_after_stop = poller.calls
    time.sleep(0.05)
    assert poller.calls == calls_after_stop


def test_loop_start_is_idempotent():
    poller = CountingPoller()
    loop = LifecycleLoop(poller, interval_ms=20)
    loop.start()
    first_thread = loop._thread
    loop.start()
    assert loop._thread is first_thread
    loop.stop()


def test_stop_before_start_is_safe():
    loop = LifecycleLoop(CountingPoller())
    loop.stop()


def test_loop_updates_state_without_manual_polls(store, tmux):
    store.add_session(_session())
    tmux.new_session(
        NewSessionOptions(
            name="orqa-ma-1-a-00112233",
            cwd=Path("/tmp"),
            env={},
            command=["sh", "-c", "sleep 0.3"],
        )
    )
    loop = LifecycleLoop(LifecyclePoller(store, tmux), interval_ms=50)
    loop.start()
    _wait_until(lambda: _state_of(store, "ma-1-a-00112233") is
LifecycleState.EXITED)
    loop.stop()


def test_idle_becomes_waiting_for_human_and_publishes(store, tmux):
    store.add_session(_session())
    tmux.new_session(
        NewSessionOptions(
            name="orqa-ma-1-a-00112233",
            cwd=Path("/tmp"),
            env={},
            command=["sh", "-c", "sleep 30"],
        )
    )
    bus = EventBus()
    clock = FakeClock()
    poller = LifecyclePoller(store, tmux, bus=bus, now_ms_fn=clock)

    poller.run_poll_once()
    assert bus.pending_count == 0

    clock.advance(IDLE_THRESHOLD_MS + 1)
    poller.run_poll_once()

    event = asyncio.run(bus.next_event())
    assert event is not None
    assert event.type == "session:state"
    assert event.payload == {"sessionId": "ma-1-a-00112233",
"state": "waiting_for_human"}


def test_pane_gone_publishes_exited(store, tmux):
    store.add_session(_session())
    bus = EventBus()
    LifecyclePoller(store, tmux, bus=bus).run_poll_once()

    event = asyncio.run(bus.next_event())
    assert event is not None
    assert event.payload == {"sessionId": "ma-1-a-00112233",
"state": "exited"}


def test_failed_db_write_publishes_nothing(store, tmux,
monkeypatch):
    store.add_session(_session())
    bus = EventBus()

    def boom(*args, **kwargs):
        raise RuntimeError("db down")

    monkeypatch.setattr(store, "update_session_state", boom)
    poller = LifecyclePoller(store, tmux, bus=bus)
    with pytest.raises(RuntimeError):
        poller.run_poll_once()
    assert bus.pending_count == 0