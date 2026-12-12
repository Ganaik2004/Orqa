import json

import pytest
from typer.testing import CliRunner

from orqa.__main__ import app
from orqa.cli.status import state_icon
from orqa.store.store import Store
from orqa.types import Channel, LifecycleState, Project, Session, SessionType, Worktree

runner = CliRunner()


@pytest.fixture(autouse=True)
def _isolated_home(tmp_path, monkeypatch):
    monkeypatch.setenv("ORQA_HOME", str(tmp_path / "data"))


def _seed(store, sid, project_id="p1", worktree_id="ma-1", state=LifecycleState.WORKING):
    store.add_session(
        Session(
            id=sid, worktree_id=worktree_id, project_id=project_id, is_main=False,
            sort_order=1.0, type=SessionType.AGENT, name="Agent",
            tmux_name=f"orqa-{sid}", use_tmux=True, channel=Channel.TMUX,
            state=state, last_transition_at="2026-11-30T00:00:00.000Z",
        )
    )


def _seed_project(store, pid="p1" , wid = "ma-1"):
    store.add_project(
        Project(
            id=pid, name=pid, path=f"/tmp/{pid}", prefix=pid[:2],
            is_git=False, default_branch="main",
            created_at="2026-11-30T00:00:00.000Z", hidden=False,
        )
    )
    store.add_worktree(
        Worktree(
            id=wid, project_id=pid, branch="main",
branch_is_placeholder=False,
            created_at="2026-11-30T00:00:00.000Z", sort_order=1.0,
        )
    )




def test_state_icon_covers_every_state():
    assert "\x1b[32m" in state_icon(LifecycleState.IDLE)
    assert "\x1b[33m" in state_icon(LifecycleState.WORKING)
    assert "\x1b[33m" in state_icon(LifecycleState.NOT_STARTED)
    assert "\x1b[31m" in state_icon(LifecycleState.DONE)
    assert "\x1b[31m" in state_icon(LifecycleState.EXITED)
    assert "\x1b[2m" in state_icon(LifecycleState.WAITING_FOR_HUMAN)


def test_status_empty():
    result = runner.invoke(app, ["status"])
    assert result.exit_code == 0
    assert "No active sessions" in result.stdout


def test_status_lists_sessions():
    store = Store()
    try:
        _seed_project(store)
        _seed(store, "ma-1-a-00112233", state=LifecycleState.WORKING)
        _seed(store, "ma-1-a-00998877", state=LifecycleState.EXITED)
    finally:
        store.close()
    result = runner.invoke(app, ["status"])
    assert result.exit_code == 0
    assert "ma-1-a-00112233 (working)" in result.stdout
    assert "ma-1-a-00998877 (exited)" in result.stdout


def test_status_project_filter():
    store = Store()
    try:
        _seed_project(store)
        _seed_project(store, pid="p2", wid="p2-1")
        _seed(store, "ma-1-a-00112233", project_id="p1")
        _seed(store, "ma-1-a-00998877", project_id="p2", worktree_id="p2-1")
    finally:
        store.close()
    result = runner.invoke(app, ["status", "--project", "p1"])
    assert "ma-1-a-00112233" in result.stdout
    assert "ma-1-a-00998877" not in result.stdout


def test_status_json():
    store = Store()
    try:
        _seed_project(store)
        _seed(store, "ma-1-a-00112233")
    finally:
        store.close()
    result = runner.invoke(app, ["status", "--json"])
    assert result.exit_code == 0
    data = json.loads(result.stdout)
    assert data[0]["id"] == "ma-1-a-00112233"
    assert data[0]["state"] == "working"


def test_status_bad_home_dies_cleanly(tmp_path, monkeypatch):
    blocker = tmp_path / "blocker"
    blocker.write_text("x", encoding="utf-8")
    monkeypatch.setenv("ORQA_HOME", str(blocker / "sub"))
    result = runner.invoke(app, ["status"])
    assert result.exit_code == 1
    assert "Cannot create" in result.stderr
    assert "Traceback" not in result.stderr