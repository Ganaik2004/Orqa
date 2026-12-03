import subprocess

import pytest

import orqa.git_utils.worktree_service as svc
from orqa.git_utils.worktree_service import (
    create_worktree_record,
    normalize_worktree_name,
    remove_worktree_record,
    reserve_next_worktree_num,
    resolve_branch_for_create,
    worktree_path,
)
from orqa.store.store import Store
from orqa.types import Project


def _init_repo_with_commit(path, branch="main"):
    subprocess.run(["git", "init", "-q", "-b", branch], cwd=path, check=True)
    subprocess.run(
        ["git", "-c", "user.email=a@b.c", "-c", "user.name=t",
         "commit", "--allow-empty", "-q", "-m", "init"],
        cwd=path,
        check=True,
    )


def _make_project(**overrides):
    defaults = dict(
        id="my-app", name="my-app", path="/abs/my-app", prefix="ma",
        is_git=True, default_branch="main", created_at="2026-11-30T00:00:00.000Z",
        hidden=False,
    )
    defaults.update(overrides)
    return Project(**defaults)


def test_reserve_basic():
    assert reserve_next_worktree_num("ma", 1, [], lambda _: False) == 1


def test_reserve_skips_existing_ids():
    assert reserve_next_worktree_num("ma", 1, ["ma-1", "ma-2"], lambda _: False) == 3


def test_reserve_skips_stray_dir():
    assert reserve_next_worktree_num("ma", 1, [], lambda w: w == "ma-1") == 2


def test_reserve_seeds_from_max_when_no_counter():
    assert reserve_next_worktree_num("ma", None, ["ma-3"], lambda _: False) == 4


def test_resolve_branch_from_prompt(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    _init_repo_with_commit(repo)
    branch, placeholder = resolve_branch_for_create(str(repo), "Implement auth flow", "ma-1")
    assert branch == "implement-auth-flow"
    assert placeholder is False


def test_resolve_branch_falls_back_to_wip(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    _init_repo_with_commit(repo)
    branch, placeholder = resolve_branch_for_create(str(repo), "a the of", "ma-1")
    assert branch == "wip/ma-1"
    assert placeholder is True


def test_resolve_branch_suffixes_on_collision(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    _init_repo_with_commit(repo)
    subprocess.run(["git", "-C", str(repo), "branch", "implement-auth-flow"], check=True)
    branch, placeholder = resolve_branch_for_create(str(repo), "Implement auth flow", "ma-1")
    assert branch == "implement-auth-flow-2"


def test_create_worktree_record_derives_branch_and_reserves_id(tmp_path, monkeypatch):
    repo = tmp_path / "repo"
    repo.mkdir()
    _init_repo_with_commit(repo)
    monkeypatch.setenv("ORQA_HOME", str(tmp_path / "data"))
    store = Store()
    store.add_project(_make_project(path=str(repo)))
    project = store.get_project("my-app")

    wt = create_worktree_record(store, project, None, "main", "Implement auth flow", None)

    assert wt.id == "ma-1"
    assert wt.branch == "implement-auth-flow"
    assert store.get_worktree("ma-1") is not None
    assert store.get_next_worktree_num("my-app") == 2
    assert (tmp_path / "data" / "projects" / "my-app" / "worktrees" / "ma-1").exists()
    store.close()


def test_create_worktree_record_increments_id(tmp_path, monkeypatch):
    repo = tmp_path / "repo"
    repo.mkdir()
    _init_repo_with_commit(repo)
    monkeypatch.setenv("ORQA_HOME", str(tmp_path / "data"))
    store = Store()
    store.add_project(_make_project(path=str(repo)))
    project = store.get_project("my-app")

    wt1 = create_worktree_record(store, project, None, "main", "First task", None)
    wt2 = create_worktree_record(store, project, None, "main", "Second task", None)

    assert wt1.id == "ma-1"
    assert wt2.id == "ma-2"
    assert store.get_next_worktree_num("my-app") == 3
    store.close()

def test_failed_create_wastes_id_never_reuses_it(tmp_path, monkeypatch):
    repo = tmp_path / "repo"
    repo.mkdir()
    _init_repo_with_commit(repo)
    monkeypatch.setenv("ORQA_HOME", str(tmp_path / "data"))
    store = Store()
    store.add_project(_make_project(path=str(repo)))
    project = store.get_project("my-app")

    real_worktree_add = svc.worktree_add
    def boom(*args, **kwargs):
        raise RuntimeError("git failed")
    monkeypatch.setattr(svc, "worktree_add", boom)

    with pytest.raises(RuntimeError):
        create_worktree_record(store, project, None, "main", "First task", None)

    assert store.get_worktrees_for_project("my-app") == []   # no row
    assert store.get_next_worktree_num("my-app") == 2        # counter advanced

    monkeypatch.setattr(svc, "worktree_add", real_worktree_add)
    wt = create_worktree_record(store, project, None, "main", "First task", None)
    assert wt.id == "ma-2"                                   # gap, not reuse
    store.close()

def _store_with_worktree(tmp_path, monkeypatch):
    repo = tmp_path / "repo"
    repo.mkdir()
    _init_repo_with_commit(repo)
    monkeypatch.setenv("ORQA_HOME", str(tmp_path / "data"))
    store = Store()
    store.add_project(_make_project(path=str(repo)))
    project = store.get_project("my-app")
    wt = create_worktree_record(store, project, None, "main", "First task", None)
    return store, wt


def test_remove_without_purge_keeps_files(tmp_path, monkeypatch):
    store, wt = _store_with_worktree(tmp_path, monkeypatch)
    remove_worktree_record(store, wt, purge=False)
    assert store.get_worktree(wt.id) is None
    assert worktree_path("my-app", wt.id).exists()
    store.close()


def test_remove_with_purge_deletes_files(tmp_path, monkeypatch):
    store, wt = _store_with_worktree(tmp_path, monkeypatch)
    remove_worktree_record(store, wt, purge=True)
    assert store.get_worktree(wt.id) is None
    assert not worktree_path("my-app", wt.id).exists()
    store.close()


def test_failed_purge_keeps_the_row(tmp_path, monkeypatch):
    store, wt = _store_with_worktree(tmp_path, monkeypatch)

    def boom(*args, **kwargs):
        raise RuntimeError("git failed")

    monkeypatch.setattr(svc, "worktree_remove", boom)
    with pytest.raises(RuntimeError):
        remove_worktree_record(store, wt, purge=True)
    assert store.get_worktree(wt.id) is not None   # git failed first, so the row is untouched
    store.close()

def test_normalize_worktree_name():
    assert normalize_worktree_name("  Auth flow  ") == "Auth flow"
    assert normalize_worktree_name("   ") is None
    assert normalize_worktree_name("x" * 80) == "x" * 60