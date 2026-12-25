import asyncio
import time
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from orqa.daemon.app import build_app
from orqa.daemon.events import ServerEvent
from orqa.proc.tmux import NewSessionOptions, Tmux
from orqa.store.store import Store
from orqa.types import Channel, LifecycleState, Session, SessionType


@pytest.fixture(autouse=True)
def _isolated_home(tmp_path, monkeypatch):
    monkeypatch.setenv("ORQA_HOME", str(tmp_path / "data"))


@pytest.fixture
def tmux():
    t = Tmux.with_socket(f"orqa-evt-{uuid.uuid4().hex[:8]}")
    yield t
    t.kill_server()


def _client(tmp_path, tmux):
    store = Store(db_path=tmp_path / "t.db")
    app = build_app(store=store, tmux=tmux, version="0.0.1",
port=7421, started_at=time.monotonic())
    return TestClient(app), store


def _next_event(client) -> ServerEvent:
    event = asyncio.run(client.app.state.bus.next_event())
    assert event is not None
    return event


def _seed_project(store, project_id="p1"):
    store.conn.execute(
        "INSERT INTO projects "
        "(id, absolutePath, prefix, isGit, defaultBranch, createdAt, hidden, directSessionSeq, nextWorktreeNum) "
        "VALUES (?, ?, ?, 0, NULL, '2024-01-01T00:00:00.000Z', 0, 0, 1)",
        (project_id, f"/tmp/{project_id}", "px"),
    )
    store.conn.commit()


def _seed_worktree(store, wid="ma-1", project="p1"):
    _seed_project(store, project)
    store.conn.execute(
        "INSERT INTO worktrees "
        "(id, projectId, name, branch, baseBranch, baseSha, createdAt, pinnedAt, hiddenAt, sortOrder, terminalSeq, agentSeq, branchIsPlaceholder) "
        "VALUES (?, ?, NULL, 'main', 'main', 'abc', '2024-01-01T00:00:00.000Z', NULL, NULL, 1.0, 0, 0, 0)",
        (wid, project),
    )
    store.conn.commit()


def _session(sid="ma-1-a-00112233"):
    return Session(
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
        state=LifecycleState.WORKING,
        last_transition_at="2024-01-01T00:00:00.000Z",
    )

def test_project_created_event(tmp_path, tmux):
    client, _ = _client(tmp_path, tmux)
    response = client.post("/api/projects", json={"path":
str(tmp_path), "name": "demo"})
    assert response.status_code == 200
    event = _next_event(client)
    assert event.type == "project:created"
    assert event.payload == response.json()


def test_project_deleted_event(tmp_path, tmux):
    client, _ = _client(tmp_path, tmux)
    client.post("/api/projects", json={"path": str(tmp_path),
"name": "demo"})
    _next_event(client)
    response = client.delete("/api/projects/demo")
    assert response.status_code == 200
    event = _next_event(client)
    assert event.type == "project:deleted"
    assert event.payload == {"projectId": "demo"}


def test_failed_write_publishes_nothing(tmp_path, tmux):
    client, _ = _client(tmp_path, tmux)
    response = client.post("/api/projects", json={"path":
str(tmp_path / "missing"), "name": "demo"})
    assert response.status_code == 400
    assert client.app.state.bus.pending_count == 0

def test_worktree_renamed_event(tmp_path, tmux):
    client, store = _client(tmp_path, tmux)
    _seed_worktree(store)
    response = client.post("/api/worktrees/ma-1/rename",
json={"name": "renamed-wt"})
    assert response.status_code == 200
    event = _next_event(client)
    assert event.type == "worktree:updated"
    assert event.payload["name"] == "renamed-wt"


def test_worktree_deleted_event(tmp_path, tmux):
    client, store = _client(tmp_path, tmux)
    _seed_worktree(store)
    response = client.delete("/api/worktrees/ma-1")
    assert response.status_code == 200
    event = _next_event(client)
    assert event.type == "worktree:deleted"
    assert event.payload == {"worktreeId": "ma-1"}


def test_session_renamed_event(tmp_path, tmux):
    client, store = _client(tmp_path, tmux)
    _seed_worktree(store)
    store.add_session(_session())
    response = client.post("/api/sessions/ma-1-a-00112233/rename",
json={"name": "New Name"})
    assert response.status_code == 200
    event = _next_event(client)
    assert event.type == "session:updated"
    assert event.payload["name"] == "New Name"


def test_terminate_publishes_session_state_done(tmp_path, tmux):
    client, store = _client(tmp_path, tmux)
    _seed_worktree(store)
    store.add_session(_session())
    tmux.new_session(
        NewSessionOptions(
            name="orqa-ma-1-a-00112233",
            cwd=Path("/tmp"),
            env={},
            command=["sh", "-c", "sleep 30"],
        )
    )
    response = client.post("/api/sessions/ma-1-a-00112233/terminate")
    assert response.status_code == 200
    event = _next_event(client)
    assert event.type == "session:state"
    assert event.payload == {"sessionId": "ma-1-a-00112233",
"state": "done"}

def test_mode_created_and_deleted_events(tmp_path, tmux):
    client, _ = _client(tmp_path, tmux)
    added = client.post("/api/modes", json={"name": "planner", "cli": "command-code", "context": "Plan first."})
    assert added.status_code == 200
    created = _next_event(client)
    assert created.type == "mode:created"
    assert created.payload["name"] == "planner"

    mode_id = added.json()["id"]
    response = client.delete(f"/api/modes/{mode_id}")
    assert response.status_code == 200
    deleted = _next_event(client)
    assert deleted.type == "mode:deleted"
    assert deleted.payload == {"modeId": mode_id}