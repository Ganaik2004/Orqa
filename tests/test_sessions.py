import json
import sqlite3

import pytest

from orqa.store.store import Store
from orqa.types import Channel, LifecycleState, Session, SessionType


def _columns(store: Store) -> set[str]:
    return {row[1] for row in store.conn.execute("PRAGMA table_info(sessions)")}


def _insert_project(store: Store, pid: str = "p1") -> None:
    store.conn.execute(
        "INSERT INTO projects "
        "(id, absolutePath, prefix, isGit, defaultBranch, createdAt, hidden, directSessionSeq, nextWorktreeNum) "
        "VALUES (?, ?, ?, ?, ?, ?, 0, 0, 1)",
        (pid, "/tmp/x", "px", 1, "main", "2024-01-01T00:00:00.000Z"),
    )
    store.conn.commit()


def test_sessions_table_has_core_columns(tmp_path):
    store = Store(db_path=tmp_path / "t.db")
    cols = _columns(store)
    for name in (
        "id", "worktreeId", "projectId", "isMain", "sortOrder",
        "type", "tmuxName", "useTmux", "state", "lastTransitionAt",
    ):
        assert name in cols, name
    store.close()


def test_is_main_requires_worktree(tmp_path):
    store = Store(db_path=tmp_path / "t.db")
    _insert_project(store)
    store.conn.execute(
        "INSERT INTO sessions (id, projectId, isMain, sortOrder, type, tmuxName, useTmux, state, lastTransitionAt) "
        "VALUES ('s1', 'p1', 0, 1.0, 'agent', 'orqa-s1', 1, 'not_started', '2024-01-01T00:00:00.000Z')"
    )
    store.conn.commit()

    with pytest.raises(sqlite3.IntegrityError):
        store.conn.execute(
            "INSERT INTO sessions (id, projectId, isMain, sortOrder, type, tmuxName, useTmux, state, lastTransitionAt) "
            "VALUES ('s2', 'p1', 1, 2.0, 'agent', 'orqa-s2', 1, 'not_started', '2024-01-01T00:00:00.000Z')"
        )
    store.close()


def test_type_check_rejects_bogus_value(tmp_path):
    store = Store(db_path=tmp_path / "t.db")
    _insert_project(store)
    with pytest.raises(sqlite3.IntegrityError):
        store.conn.execute(
            "INSERT INTO sessions (id, projectId, isMain, sortOrder, type, tmuxName, useTmux, state, lastTransitionAt) "
            "VALUES ('s3', 'p1', 0, 1.0, 'bogus', 'orqa-s3', 1, 'not_started', '2024-01-01T00:00:00.000Z')"
        )
    store.close()


def test_session_to_wire_uses_camel_keys_and_snake_values():
    s = Session(
        id="ma-1-a-00112233",
        worktree_id="ma-1",
        project_id="p1",
        is_main=True,
        sort_order=1.0,
        type=SessionType.AGENT,
        name="Agent 1",
        tmux_name="orqa-ma-1-a-00112233",
        use_tmux=True,
        channel=Channel.TMUX,
        state=LifecycleState.NOT_STARTED,
        last_transition_at="2024-01-01T00:00:00.000Z",
    )
    wire = s.to_wire()
    assert wire["isMain"] is True
    assert wire["worktreeId"] == "ma-1"
    assert wire["type"] == "agent"
    assert wire["state"] == "not_started"
    assert wire["channel"] == "tmux"
    assert wire["tmuxName"] == "orqa-ma-1-a-00112233"


def test_session_wire_is_json_serializable():
    s = Session(
        id="ma-1-a-00112233",
        project_id="p1",
        sort_order=1.0,
        type=SessionType.AGENT,
        tmux_name="orqa-ma-1-a-00112233",
        use_tmux=True,
        state=LifecycleState.WAITING_FOR_HUMAN,
        last_transition_at="2024-01-01T00:00:00.000Z",
    )
    text = json.dumps(s.to_wire())
    assert '"waiting_for_human"' in text
    assert '"projectId"' in text

_SESSION_SQL = (
    "INSERT INTO sessions (id, projectId, isMain, sortOrder, type, tmuxName, useTmux, state, lastTransitionAt) "
    "VALUES (?, ?, ?, 1.0, 'agent', 'orqa-x', 1, 'not_started', '2024-01-01T00:00:00.000Z')"
)


def test_bogus_type_fails_on_the_check(tmp_path):
    store = Store(db_path=tmp_path / "t.db")
    _insert_project(store)
    with pytest.raises(sqlite3.IntegrityError, match="CHECK"):
        store.conn.execute(
            "INSERT INTO sessions (id, projectId, isMain, sortOrder, type, tmuxName, useTmux, state, lastTransitionAt) "
            "VALUES ('s9', 'p1', 0, 1.0, 'bogus', 'orqa-s9', 1, 'not_started', '2024-01-01T00:00:00.000Z')"
        )
    store.close()


def test_unknown_project_is_rejected(tmp_path):
    store = Store(db_path=tmp_path / "t.db")
    with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY"):
        store.conn.execute(_SESSION_SQL, ("s1", "no-such-project", 0))
    store.close()


def test_deleting_project_deletes_its_sessions(tmp_path):
    store = Store(db_path=tmp_path / "t.db")
    _insert_project(store)
    store.conn.execute(_SESSION_SQL, ("s1", "p1", 0))
    store.conn.commit()
    store.conn.execute("DELETE FROM projects WHERE id = 'p1'")
    store.conn.commit()
    count = store.conn.execute("SELECT COUNT(*) FROM sessions").fetchone()[0]
    assert count == 0
    store.close()


def test_wire_values_are_plain_str_not_enum():
    s = Session(
        id="ma-1-a-00112233", project_id="p1", sort_order=1.0,
        type=SessionType.AGENT, tmux_name="orqa-ma-1-a-00112233", use_tmux=True,
        state=LifecycleState.IDLE, last_transition_at="2024-01-01T00:00:00.000Z",
    )
    wire = s.to_wire()
    assert type(wire["type"]) is str
    assert type(wire["state"]) is str