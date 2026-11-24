import pytest

from orqa.errors import ConflictError, NotFoundError
from orqa.store.store import Store
from orqa.types import Project


def make_project(id="my-app", **overrides):
    defaults = dict(
        id=id,
        name=id,
        path=f"/abs/{id}",
        prefix="ma",
        is_git=True,
        default_branch="main",
        created_at="1732000000000",
        hidden=False,
    )
    defaults.update(overrides)
    return Project(**defaults)


def test_add_and_get(tmp_path):
    store = Store(tmp_path / "test.db")
    store.add_project(make_project())
    p = store.get_project("my-app")
    assert p is not None
    assert p.id == "my-app"
    assert p.name == "my-app"
    assert p.is_git is True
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
    p = make_project(is_git=False, default_branch=None)
    wire = p.to_wire()
    assert wire["isGit"] is False
    assert "defaultBranch" not in wire
    assert wire["name"] == p.id
    assert wire["createdAt"] == "1732000000000"
