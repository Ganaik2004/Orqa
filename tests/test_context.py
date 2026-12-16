import uuid

import pytest

from orqa.agents.context import build_orqa_env
from orqa.proc.tmux import NewSessionOptions, Tmux
from orqa.types import Channel, LifecycleState, Session, SessionType


def _session(sid="ma-1-a-00112233"):
    return Session(
        id=sid, worktree_id="ma-1", project_id="my-app", is_main=False,
        sort_order=1.0, type=SessionType.AGENT, name="Agent 1",
        tmux_name=f"orqa-{sid}", use_tmux=True, channel=Channel.TMUX,
        state=LifecycleState.WORKING,
        last_transition_at="2026-11-30T00:00:00.000Z",
    )


@pytest.fixture
def tmux():
    t = Tmux.with_socket(f"orqa-env-{uuid.uuid4().hex[:8]}")
    yield t
    t.kill_server()


def test_build_orqa_env_basic(tmp_path, monkeypatch):
    monkeypatch.setenv("ORQA_HOME", str(tmp_path / "data"))
    env = build_orqa_env(project_id="my-app", worktree_id="ma-1",
session=_session())
    assert env["ORQA_SESSION"] == "ma-1-a-00112233"
    assert env["ORQA_PROJECT"] == "my-app"
    assert env["ORQA_WORKTREE"] == "ma-1"
    assert env["ORQA_DATA_DIR"].endswith("/projects/my-app")


def test_build_orqa_env_without_worktree(tmp_path, monkeypatch):
    monkeypatch.setenv("ORQA_HOME", str(tmp_path / "data"))
    env = build_orqa_env(project_id="my-app", worktree_id=None,
session=_session())
    assert "ORQA_WORKTREE" not in env


def test_orqa_env_reaches_a_real_tmux_session(tmp_path, monkeypatch, tmux):
    monkeypatch.setenv("ORQA_HOME", str(tmp_path / "data"))
    env = build_orqa_env(project_id="my-app", worktree_id="ma-1",
session=_session())
    name = "orqa-env-check"
    tmux.new_session(
        NewSessionOptions(name=name, cwd=None, env=env, command=["sh", "-c",
"sleep 30"])
    )
    out = tmux._run(["show-environment", "-t", name, "ORQA_SESSION"])
    assert "ORQA_SESSION=ma-1-a-00112233" in out
    tmux.kill_session(name)

def test_build_orqa_env_includes_daemon_url():
        from orqa.daemon.config import save_config

        save_config({"port": 7421})
        env = build_orqa_env(project_id="p1", worktree_id="ma-1", session=_session())
        assert env["ORQA_DAEMON_URL"] == "http://127.0.0.1:7421"