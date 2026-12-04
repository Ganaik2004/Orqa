import pytest

from orqa.errors import ConflictError, NotFoundError
from orqa.store.store import Store
from orqa.types import Channel, LifecycleState, Session, SessionNameSource, SessionType


def _insert_project(store: Store, pid: str = "p1") -> None:
    store.conn.execute(
        "INSERT INTO projects "
        "(id, absolutePath, prefix, isGit, defaultBranch, createdAt, hidden, directSessionSeq, nextWorktreeNum) "
        "VALUES (?, ?, ?, ?, ?, ?, 0, 0, 1)",
        (pid, "/tmp/x", "px", 1, "main", "2024-01-01T00:00:00.000Z"),
    )
    store.conn.commit()


def _insert_worktree(store: Store, wid: str = "ma-1", pid: str = "p1") -> None:
    store.conn.execute(
        "INSERT INTO worktrees "
        "(id, projectId, name, branch, baseBranch, baseSha, createdAt, pinnedAt, hiddenAt, sortOrder, terminalSeq, agentSeq, branchIsPlaceholder) "
        "VALUES (?, ?, NULL, 'main', 'main', 'abc', '2024-01-01T00:00:00.000Z', NULL, NULL, 1.0, 0, 0, 0)",
        (wid, pid),
    )
    store.conn.commit()


def _session(sid: str = "ma-1-a-00112233", **overrides) -> Session:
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
        state=LifecycleState.NOT_STARTED,
        last_transition_at="2024-01-01T00:00:00.000Z",
    )
    base.update(overrides)
    return Session(**base)


def test_add_and_get_session_roundtrip(tmp_path):
    store = Store(db_path=tmp_path / "t.db")
    _insert_project(store)
    _insert_worktree(store)
    store.add_session(_session())
    got = store.get_session("ma-1-a-00112233")
    assert got is not None
    assert got.id == "ma-1-a-00112233"
    assert got.worktree_id == "ma-1"
    assert got.type is SessionType.AGENT
    assert got.state is LifecycleState.NOT_STARTED
    store.close()


def test_add_session_duplicate_conflicts(tmp_path):
    store = Store(db_path=tmp_path / "t.db")
    _insert_project(store)
    _insert_worktree(store)
    store.add_session(_session())
    with pytest.raises(ConflictError):
        store.add_session(_session())
    store.close()


def test_get_sessions_for_worktree_filters_and_orders(tmp_path):
    store = Store(db_path=tmp_path / "t.db")
    _insert_project(store)
    _insert_worktree(store)
    _insert_worktree(store, "ma-2")
    store.add_session(_session(sid="ma-1-a-00112233", sort_order=2.0))
    store.add_session(_session(sid="ma-1-a-00aabbcc", sort_order=1.0))
    store.add_session(_session(sid="ma-2-a-00112233", worktree_id="ma-2", sort_order=1.0))
    ids = [s.id for s in store.get_sessions_for_worktree("ma-1")]
    assert ids == ["ma-1-a-00aabbcc", "ma-1-a-00112233"]
    store.close()


def test_get_sessions_for_project(tmp_path):
    store = Store(db_path=tmp_path / "t.db")
    _insert_project(store)
    _insert_worktree(store)
    store.add_session(_session(sid="ma-1-a-00112233"))
    store.add_session(_session(sid="ma-1-t-00112233", type=SessionType.TERMINAL, is_main=False))
    assert len(store.get_sessions_for_project("p1")) == 2
    store.close()


def test_update_session_state_returns_true_and_updates(tmp_path):
    store = Store(db_path=tmp_path / "t.db")
    _insert_project(store)
    _insert_worktree(store)
    store.add_session(_session())
    ok = store.update_session_state(
        "ma-1-a-00112233", LifecycleState.WAITING_FOR_HUMAN, None, "2024-01-01T00:00:05.000Z"
    )
    assert ok is True
    got = store.get_session("ma-1-a-00112233")
    assert got.state is LifecycleState.WAITING_FOR_HUMAN
    assert got.last_transition_at == "2024-01-01T00:00:05.000Z"
    store.close()


def test_update_session_state_missing_returns_false(tmp_path):
    store = Store(db_path=tmp_path / "t.db")
    _insert_project(store)
    _insert_worktree(store)
    ok = store.update_session_state(
        "nope", LifecycleState.DONE, None, "2024-01-01T00:00:05.000Z"
    )
    assert ok is False
    store.close()


def test_rename_session_sets_name_and_source(tmp_path):
    store = Store(db_path=tmp_path / "t.db")
    _insert_project(store)
    _insert_worktree(store)
    store.add_session(_session())
    store.rename_session("ma-1-a-00112233", "My Agent", SessionNameSource.USER)
    got = store.get_session("ma-1-a-00112233")
    assert got.name == "My Agent"
    assert got.name_source is SessionNameSource.USER
    store.close()


def test_delete_session_removes_it(tmp_path):
    store = Store(db_path=tmp_path / "t.db")
    _insert_project(store)
    _insert_worktree(store)
    store.add_session(_session())
    store.delete_session("ma-1-a-00112233")
    assert store.get_session("ma-1-a-00112233") is None
    store.close()


def test_delete_session_missing_raises(tmp_path):
    store = Store(db_path=tmp_path / "t.db")
    _insert_project(store)
    _insert_worktree(store)
    with pytest.raises(NotFoundError):
        store.delete_session("nope")
    store.close()


def test_row_mapping_roundtrips_enums(tmp_path):
    store = Store(db_path=tmp_path / "t.db")
    _insert_project(store)
    _insert_worktree(store)
    store.add_session(
        _session(
            name_source=SessionNameSource.AUTO,
            channel=Channel.TMUX,
            state=LifecycleState.WORKING,
        )
    )
    got = store.get_session("ma-1-a-00112233")
    assert got.name_source is SessionNameSource.AUTO
    assert got.channel is Channel.TMUX
    assert got.state is LifecycleState.WORKING
    store.close()


def test_row_mapping_unknown_state_defaults_to_idle(tmp_path):
    store = Store(db_path=tmp_path / "t.db")
    _insert_project(store)
    _insert_worktree(store)
    store.add_session(_session())
    store.conn.execute(
        "UPDATE sessions SET state = 'something_unknown' WHERE id = 'ma-1-a-00112233'"
    )
    store.conn.commit()
    got = store.get_session("ma-1-a-00112233")
    assert got.state is LifecycleState.IDLE
    store.close()

def test_get_sessions_for_project_filters_by_project(tmp_path):
    store = Store(db_path=tmp_path / "t.db")
    _insert_project(store)
    _insert_project(store, "p2")
    _insert_worktree(store)
    store.add_session(_session(sid="ma-1-a-00112233"))
    store.add_session(_session(sid="zz-1-a-00112233", worktree_id=None, project_id="p2"))
    ids = [s.id for s in store.get_sessions_for_project("p1")]
    assert ids == ["ma-1-a-00112233"]
    store.close()


def test_roundtrip_booleans_and_nulls(tmp_path):
    store = Store(db_path=tmp_path / "t.db")
    _insert_project(store)
    _insert_worktree(store)
    store.add_session(_session(is_main=True, use_tmux=False))
    got = store.get_session("ma-1-a-00112233")
    assert got.is_main is True
    assert got.use_tmux is False
    assert got.channel is None and got.reason is None
    store.close()


def test_update_state_stores_reason(tmp_path):
    store = Store(db_path=tmp_path / "t.db")
    _insert_project(store)
    _insert_worktree(store)
    store.add_session(_session())
    store.update_session_state("ma-1-a-00112233", LifecycleState.EXITED, "crashed", "2024-01-01T00:00:09.000Z")
    got = store.get_session("ma-1-a-00112233")
    assert got.reason == "crashed" and got.state is LifecycleState.EXITED
    store.close()


def test_unknown_channel_reads_as_none(tmp_path):
    store = Store(db_path=tmp_path / "t.db")
    _insert_project(store)
    _insert_worktree(store)
    store.add_session(_session(channel=Channel.TMUX))
    store.conn.execute("UPDATE sessions SET channel = 'garbage'")
    store.conn.commit()
    assert store.get_session("ma-1-a-00112233").channel is None
    store.close()


def test_rename_without_source_clears_it(tmp_path):
    store = Store(db_path=tmp_path / "t.db")
    _insert_project(store)
    _insert_worktree(store)
    store.add_session(_session(name_source=SessionNameSource.USER))
    store.rename_session("ma-1-a-00112233", "New")
    assert store.get_session("ma-1-a-00112233").name_source is None  # documents the trap
    store.close()