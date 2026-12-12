import json

import pytest
from typer.testing import CliRunner

from orqa.__main__ import app
from orqa.cli.summary import build_summary_json, glyph_for_state
from orqa.store.store import Store
from orqa.types import Channel, LifecycleState, Project, Session, SessionType, Worktree

runner = CliRunner()


@pytest.fixture(autouse=True)
def _isolated_home(tmp_path, monkeypatch):
    monkeypatch.setenv("ORQA_HOME", str(tmp_path / "data"))


def _seed_project(store, pid="p1", wids=("ma-1",)):
    store.add_project(
        Project(
            id=pid, name=pid, path=f"/tmp/{pid}", prefix=pid[:2],
            is_git=False, default_branch="main",
            created_at="2026-11-30T00:00:00.000Z", hidden=False,
        )
    )
    for i, wid in enumerate(wids):
        store.add_worktree(
            Worktree(
                id=wid, project_id=pid, branch=f"branch-{i}", branch_is_placeholder=False,
                created_at="2026-11-30T00:00:00.000Z", sort_order=float(i),
            )
        )


def _seed_session(store, sid, worktree_id="ma-1", state=LifecycleState.WORKING):
    store.add_session(
        Session(
            id=sid, worktree_id=worktree_id, project_id="p1", is_main=False,
            sort_order=1.0, type=SessionType.AGENT, name="Agent",
            tmux_name=f"orqa-{sid}", use_tmux=True, channel=Channel.TMUX,
            state=state, last_transition_at="2026-11-30T00:00:00.000Z",
        )
    )


def test_glyph_for_state_covers_every_state():
    assert "\x1b[32m" in glyph_for_state(LifecycleState.WORKING)
    assert "\x1b[2m" in glyph_for_state(LifecycleState.IDLE)
    assert "\x1b[33m" in glyph_for_state(LifecycleState.NOT_STARTED)
    assert "\x1b[34m" in glyph_for_state(LifecycleState.DONE)
    assert "\x1b[31m" in glyph_for_state(LifecycleState.EXITED)
    assert "\x1b[2m" in glyph_for_state(LifecycleState.WAITING_FOR_HUMAN)


def test_build_summary_json_groups_and_drops_orphans():
    wt = Worktree(
        id="ma-1", project_id="p1", branch="main", branch_is_placeholder=False,
        created_at="2026-11-30T00:00:00.000Z", sort_order=1.0,
    )
    sessions = [
        _session_obj("ma-1-a-00112233", state=LifecycleState.WORKING),
        _session_obj("nope-1-a-00000000", worktree_id="nope"),
    ]
    payload = build_summary_json([wt], sessions)
    assert payload["worktrees"][0]["branch"] == "main"
    assert len(payload["worktrees"][0]["sessions"]) == 1
    assert payload["worktrees"][0]["sessions"][0]["id"] == "ma-1-a-00112233"

def _session_obj(sid, worktree_id="ma-1", state=LifecycleState.WORKING):
        return Session(
            id=sid, worktree_id=worktree_id, project_id="p1", is_main=False,
            sort_order=1.0, type=SessionType.AGENT, name="Agent",
            tmux_name=f"orqa-{sid}", use_tmux=True, channel=Channel.TMUX,
            state=state, last_transition_at="2026-11-30T00:00:00.000Z",
        )

def test_summary_empty():
    result = runner.invoke(app, ["summary"])
    assert result.exit_code == 0
    assert "No worktrees match filter." in result.stdout


def test_summary_groups_by_worktree():
    store = Store()
    try:
        _seed_project(store, wids=("ma-1", "ma-2"))
        _seed_session(store, "ma-1-a-00112233", state=LifecycleState.WORKING)
        _seed_session(store, "ma-1-a-00998877", state=LifecycleState.DONE)
        _seed_session(store, "ma-2-a-00445566", worktree_id="ma-2", state=LifecycleState.EXITED)
    finally:
        store.close()
    result = runner.invoke(app, ["summary"])
    assert "ma-1 [branch-0] · 2 sessions" in result.stdout
    assert "ma-2 [branch-1] · 1 sessions" in result.stdout


def test_summary_project_filter():
    store = Store()
    try:
        _seed_project(store, pid="p1", wids=("ma-1",))
        _seed_project(store, pid="p2", wids=("ma-2",))
        _seed_session(store, "ma-1-a-00112233", worktree_id="ma-1")
        _seed_session(store, "ma-2-a-00998877", worktree_id="ma-2", state=LifecycleState.DONE)
    finally:
        store.close()
    result = runner.invoke(app, ["summary", "--project", "p1"])
    assert "ma-1" in result.stdout
    assert "ma-2" not in result.stdout


def test_summary_json_shape():
    store = Store()
    try:
        _seed_project(store, wids=("ma-1",))
        _seed_session(store, "ma-1-a-00112233")
    finally:
        store.close()
    result = runner.invoke(app, ["summary", "--json"])
    data = json.loads(result.stdout)
    assert "generatedAt" in data
    wt = data["worktrees"][0]
    assert wt["id"] == "ma-1"
    s = wt["sessions"][0]
    assert s["id"] == "ma-1-a-00112233"
    assert s["isMain"] is False
    assert s["state"] == "working"
    assert "lastTransitionAt" in s