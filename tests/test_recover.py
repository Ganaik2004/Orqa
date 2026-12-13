import uuid

import pytest

from orqa.daemon.recover import RECOVERED_EXITED, RECOVERED_WORKING, recover_not_started_sessions
from orqa.proc.tmux import NewSessionOptions, Tmux
from orqa.store.store import Store
from orqa.types import Channel, LifecycleState, Session, SessionType


@pytest.fixture
def tmux():
    t = Tmux.with_socket(f"orqa-rec-{uuid.uuid4().hex[:8]}")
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


def _session(state=LifecycleState.NOT_STARTED, sid="ma-1-a-00112233",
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


def _session_row(store, sid):
    got = store.get_session(sid)
    assert got is not None
    return got


def test_not_started_with_live_tmux_becomes_working(store, tmux):
    store.add_session(_session())
    tmux.new_session(
        NewSessionOptions(
            name="orqa-ma-1-a-00112233",
            cwd=__import__("pathlib").Path("/tmp"),
            env={},
            command=["sh", "-c", "sleep 30"],
        )
    )
    recover_not_started_sessions(store, tmux)
    row = _session_row(store, "ma-1-a-00112233")
    assert row.state is LifecycleState.WORKING
    assert row.reason == RECOVERED_WORKING


def test_not_started_without_tmux_becomes_exited(store, tmux):
    store.add_session(_session())
    recover_not_started_sessions(store, tmux)
    row = _session_row(store, "ma-1-a-00112233")
    assert row.state is LifecycleState.EXITED
    assert row.reason == RECOVERED_EXITED


@pytest.mark.parametrize("state", [
    LifecycleState.WORKING,
    LifecycleState.WAITING_FOR_HUMAN,
    LifecycleState.DONE,
    LifecycleState.EXITED,
])
def test_other_states_are_untouched(store, tmux, state):
    store.add_session(_session(state=state))
    recover_not_started_sessions(store, tmux)
    assert _session_row(store, "ma-1-a-00112233").state is state


def test_list_error_skips_recovery(store, tmux, monkeypatch):
    store.add_session(_session())
    monkeypatch.setattr(tmux, "list_session_names", lambda: None)
    recover_not_started_sessions(store, tmux)
    assert _session_row(store, "ma-1-a-00112233").state is LifecycleState.NOT_STARTED


def test_non_tmux_session_untouched(store, tmux):
    store.add_session(_session(use_tmux=False))
    recover_not_started_sessions(store, tmux)
    assert _session_row(store, "ma-1-a-00112233").state is LifecycleState.NOT_STARTED