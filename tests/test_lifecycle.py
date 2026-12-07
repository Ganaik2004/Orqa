import uuid

import pytest

from orqa.daemon.lifecycle import LifecyclePoller, should_skip
from orqa.proc.tmux import Tmux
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