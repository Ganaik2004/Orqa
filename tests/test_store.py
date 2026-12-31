import pytest

from orqa.errors import ConflictError, NotFoundError
from orqa.store.schema import add_column_if_missing
from orqa.store.store import Store
from orqa.types import Project, Worktree, WorktreeStatus


def make_project(id="my-app", **overrides):
    defaults = dict(
        id=id,
        name=id,
        repo_path=f"/abs/{id}",
        prefix="ma",
        default_branch="main",
        created_at="1732000000000",
        hidden=False,
    )
    defaults.update(overrides)
    return Project(**defaults)


def make_worktree(id="ma-1", **overrides):
    defaults = dict(
        id=id,
        project_id="my-app",
        name=None,
        branch="feature",
        base_branch="main",
        path=f"/abs/worktrees/{id}",
        status=WorktreeStatus.ACTIVE,
        created_at="2026-11-30T00:00:00.000Z",
    )
    defaults.update(overrides)
    return Worktree(**defaults)


def test_add_and_get(tmp_path):
    store = Store(tmp_path / "test.db")
    store.add_project(make_project())
    p = store.get_project("my-app")
    assert p is not None
    assert p.id == "my-app"
    assert p.name == "my-app"
    assert p.repo_path == "/abs/my-app"
    assert p.default_branch == "main"
    store.close()


def test_add_duplicate_conflicts(tmp_path):
    store = Store(tmp_path / "test.db")
    store.add_project(make_project())
    with pytest.raises(ConflictError):
        store.add_project(make_project())
    store.close()


def test_get_unknown_is_none(tmp_path):
    store = Store(tmp_path / "test.db")
    assert store.get_project("nope") is None
    store.close()


def test_delete(tmp_path):
    store = Store(tmp_path / "test.db")
    store.add_project(make_project())
    store.delete_project("my-app")
    assert store.get_project("my-app") is None
    store.close()


def test_delete_unknown_raises(tmp_path):
    store = Store(tmp_path / "test.db")
    with pytest.raises(NotFoundError):
        store.delete_project("nope")
    store.close()


def test_pragmas(tmp_path):
    store = Store(tmp_path / "test.db")
    assert store.conn.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
    assert store.conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1
    store.close()


def test_wire_omits_none_default_branch():
    p = make_project(default_branch=None)
    wire = p.to_wire()
    assert "defaultBranch" not in wire
    assert wire["name"] == p.id
    assert wire["repoPath"] == "/abs/my-app"
    assert wire["createdAt"] == "1732000000000"


def test_v1_tables_exist(tmp_path):
    store = Store(tmp_path / "test.db")
    tables = {row["name"] for row in store.conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    for expected in ("projects", "worktrees", "agent_sessions", "chat_events", "permission_requests", "settings"):
        assert expected in tables
    store.close()


def test_worktree_fk_cascade(tmp_path):
    store = Store(tmp_path / "test.db")
    store.add_project(make_project())
    store.add_worktree(make_worktree())
    store.delete_project("my-app")
    row = store.conn.execute("SELECT id FROM worktrees WHERE id = 'ma-1'").fetchone()
    assert row is None
    store.close()


def test_add_column_if_missing_idempotent(tmp_path):
    store = Store(tmp_path / "test.db")
    add_column_if_missing(store.conn, "worktrees", "testCol2", "TEXT")
    cols = [row["name"] for row in store.conn.execute("PRAGMA table_info(worktrees)")]
    assert cols.count("testCol2") == 1
    store.close()


def test_add_and_get_worktree(tmp_path):
    store = Store(tmp_path / "test.db")
    store.add_project(make_project())
    store.add_worktree(make_worktree())
    w = store.get_worktree("ma-1")
    assert w is not None
    assert w.project_id == "my-app"
    assert w.branch == "feature"
    assert w.path == "/abs/worktrees/ma-1"
    store.close()


def test_add_duplicate_worktree_conflicts(tmp_path):
    store = Store(tmp_path / "test.db")
    store.add_project(make_project())
    store.add_worktree(make_worktree())
    with pytest.raises(ConflictError):
        store.add_worktree(make_worktree())
    store.close()


def test_get_worktrees_for_project(tmp_path):
    store = Store(tmp_path / "test.db")
    store.add_project(make_project())
    store.add_worktree(make_worktree(id="ma-1"))
    store.add_worktree(make_worktree(id="ma-2"))
    ids = {w.id for w in store.get_worktrees_for_project("my-app")}
    assert ids == {"ma-1", "ma-2"}
    store.close()


def test_rename_worktree(tmp_path):
    store = Store(tmp_path / "test.db")
    store.add_project(make_project())
    store.add_worktree(make_worktree())
    store.rename_worktree("ma-1", "Auth flow")
    assert store.get_worktree("ma-1").name == "Auth flow"
    store.rename_worktree("ma-1", None)
    assert store.get_worktree("ma-1").name is None
    store.close()


def test_delete_worktree(tmp_path):
    store = Store(tmp_path / "test.db")
    store.add_project(make_project())
    store.add_worktree(make_worktree())
    store.delete_worktree("ma-1")
    assert store.get_worktree("ma-1") is None
    store.close()


def test_next_worktree_num_roundtrip(tmp_path):
    store = Store(tmp_path / "test.db")
    store.add_project(make_project())
    assert store.get_next_worktree_num("my-app") == 1
    store.set_next_worktree_num("my-app", 7)
    assert store.get_next_worktree_num("my-app") == 7
    store.close()


def test_worktree_wire_shape():
    w = make_worktree(name=None, base_branch=None)
    wire = w.to_wire()
    assert wire["id"] == "ma-1"
    assert "name" not in wire
    assert "baseBranch" not in wire
    assert wire["path"] == "/abs/worktrees/ma-1"
    assert wire["status"] == "active"


def test_delete_missing_worktree_raises(tmp_path):
    store = Store(tmp_path / "test.db")
    with pytest.raises(NotFoundError):
        store.delete_worktree("nope")
    store.close()
