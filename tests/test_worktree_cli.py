import json
import os
import subprocess
import uuid

import pytest
from typer.testing import CliRunner

from orqa.__main__ import app
from orqa.proc.tmux import Tmux
from orqa.store.store import Store
from orqa.types import LifecycleState, Project


@pytest.fixture(autouse=True)
def _isolated_tmux(monkeypatch):
    socket = f"orqa-cli-{uuid.uuid4().hex[:8]}"
    monkeypatch.setenv("ORQA_TMUX_SOCKET", socket)
    yield socket
    Tmux.with_socket(socket).kill_server()


runner = CliRunner()


def _setup(tmp_path, monkeypatch):
    monkeypatch.setenv("ORQA_HOME", str(tmp_path / "data"))
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=repo, check=True)
    subprocess.run(
        ["git", "-c", "user.email=a@b.c", "-c", "user.name=t",
         "commit", "--allow-empty", "-q", "-m", "init"],
        cwd=repo,
        check=True,
    )
    store = Store()
    store.add_project(
        Project(
            id="my-app", name="my-app", path=str(repo), prefix="ma",
            is_git=True, default_branch="main",
            created_at="2026-11-30T00:00:00.000Z", hidden=False,
        )
    )
    store.close()
    return repo


def test_create_prints_id_last(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    result = runner.invoke(app, ["worktree", "create", "my-app", "--prompt", "Implement auth flow"])
    assert result.exit_code == 0
    assert result.stdout.strip().splitlines()[-1] == "ma-1"


def test_create_unknown_project_exit_2(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    result = runner.invoke(app, ["worktree", "create", "nope"])
    assert result.exit_code == 2


def test_create_non_git_project_exit_3(tmp_path, monkeypatch):
    monkeypatch.setenv("ORQA_HOME", str(tmp_path / "data"))
    d = tmp_path / "plain"
    d.mkdir()
    store = Store()
    store.add_project(
        Project(
            id="plain", name="plain", path=str(d), prefix="pl",
            is_git=False, default_branch=None,
            created_at="2026-11-30T00:00:00.000Z", hidden=False,
        )
    )
    store.close()
    result = runner.invoke(app, ["worktree", "create", "plain"])
    assert result.exit_code == 3


def test_rm_then_create_does_not_reuse_id(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    first = runner.invoke(app, ["worktree", "create", "my-app", "--prompt", "First"])
    assert first.stdout.strip().splitlines()[-1] == "ma-1"

    rm = runner.invoke(app, ["worktree", "rm", "ma-1"], input="ma-1\n")
    assert rm.exit_code == 0

    second = runner.invoke(app, ["worktree", "create", "my-app", "--prompt", "Second"])
    assert second.stdout.strip().splitlines()[-1] == "ma-2"


def test_ls_lists_worktrees(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    runner.invoke(app, ["worktree", "create", "my-app", "--prompt", "Implement auth flow"])
    result = runner.invoke(app, ["worktree", "ls"])
    assert result.exit_code == 0
    assert "ma-1" in result.stdout
    assert "implement-auth-flow" in result.stdout


def test_info_shows_fields(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    runner.invoke(app, ["worktree", "create", "my-app", "--prompt", "Implement auth flow"])
    result = runner.invoke(app, ["worktree", "info", "ma-1"])
    assert result.exit_code == 0
    assert "ma-1" in result.stdout
    assert "implement-auth-flow" in result.stdout


def test_rename(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    runner.invoke(app, ["worktree", "create", "my-app", "--prompt", "First"])
    result = runner.invoke(app, ["worktree", "rename", "ma-1", "My worktree"])
    assert result.exit_code == 0
    info = runner.invoke(app, ["worktree", "info", "ma-1"])
    assert "My worktree" in info.stdout


def test_done(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    runner.invoke(app, ["worktree", "create", "my-app", "--prompt", "First"])
    result = runner.invoke(app, ["worktree", "done", "ma-1"])
    assert result.exit_code == 0
    assert "marked as done" in result.stdout

def test_ls_json_is_a_single_json_value(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    runner.invoke(app, ["worktree", "create", "my-app", "--prompt", "First"])
    result = runner.invoke(app, ["worktree", "ls", "--json"])
    assert json.loads(result.stdout)[0]["id"] == "ma-1"


def test_rm_purge_removes_files(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    runner.invoke(app, ["worktree", "create", "my-app", "--prompt", "First"])
    wt_dir = tmp_path / "data" / "projects" / "my-app" / "worktrees" / "ma-1"
    assert wt_dir.exists()
    result = runner.invoke(app, ["worktree", "rm", "ma-1", "--purge"], input="ma-1\n")
    assert result.exit_code == 0
    assert not wt_dir.exists()




def test_rm_unknown_worktree_exit_2_without_prompting(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    result = runner.invoke(app, ["worktree", "rm", "nope"])   # no input given
    assert result.exit_code == 2


def test_create_spawns_main_session(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    result = runner.invoke(app, ["worktree", "create", "my-app", "--prompt", "Implement auth flow"])
    assert result.exit_code == 0
    worktree_id = result.stdout.strip().splitlines()[-1]

    store = Store()
    try:
        sessions = store.get_sessions_for_worktree(worktree_id)
        main = [s for s in sessions if s.is_main]
        assert len(main) == 1
        assert main[0].state is LifecycleState.WORKING
        assert Tmux.with_socket(os.environ["ORQA_TMUX_SOCKET"]).has_session(main[0].tmux_name) is True
    finally:
        store.close()