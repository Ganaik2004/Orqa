import subprocess
import time
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from orqa.daemon.app import build_app
from orqa.proc.tmux import NewSessionOptions, Tmux
from orqa.store.store import Store
from orqa.types import Channel, LifecycleState, Session, SessionType


@pytest.fixture
def tmux():
    t = Tmux.with_socket(f"orqa-sr-{uuid.uuid4().hex[:8]}")
    yield t
    t.kill_server()


def _client(tmp_path, tmux):
    store = Store(db_path=tmp_path / "t.db")
    _seed_world(store)
    app = build_app(store=store, tmux=tmux, version="0.0.1",
port=7421, started_at=time.monotonic())
    return TestClient(app), store


def _seed_world(store):
    store.conn.execute(
        "INSERT INTO projects "
        "(id, absolutePath, prefix, isGit, defaultBranch, createdAt, hidden, directSessionSeq, nextWorktreeNum) "
        "VALUES ('p1', '/tmp/p1', 'px', 0, NULL, '2024-01-01T00:00:00.000Z', 0, 0, 1)"
    )
    store.conn.execute(
        "INSERT INTO worktrees "
        "(id, projectId, name, branch, baseBranch, baseSha, createdAt, pinnedAt, hiddenAt, sortOrder, terminalSeq, agentSeq, branchIsPlaceholder) "
        "VALUES ('ma-1', 'p1', NULL, 'main', 'main', 'abc', '2024-01-01T00:00:00.000Z', NULL, NULL, 1.0, 0, 0, 0)"
    )
    store.conn.commit()


def _session(sid="ma-1-a-00112233", state=LifecycleState.WORKING,
**overrides):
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
        channel=Channel.TMUX,
        state=state,
        last_transition_at="2024-01-01T00:00:00.000Z",
    )
    base.update(overrides)
    return Session(**base)


def _alive_tmux(tmux, sid="ma-1-a-00112233"):
    tmux.new_session(
        NewSessionOptions(
            name=f"orqa-{sid}",
            cwd=Path("/tmp"),
            env={},
            command=["sh", "-c", "sleep 30"],
        )
    )


def test_list_sessions(tmp_path, tmux):
    client, store = _client(tmp_path, tmux)
    store.add_session(_session())
    store.add_session(_session(sid="ma-1-a-99aabbcc"))
    listing = client.get("/api/sessions")
    assert listing.status_code == 200
    assert len(listing.json()) == 2


def test_get_known_and_unknown(tmp_path, tmux):
    client, store = _client(tmp_path, tmux)
    store.add_session(_session())
    assert client.get("/api/sessions/ma-1-a-00112233").status_code == 200
    assert client.get("/api/sessions/ghost").status_code == 404


def test_send_to_alive_session(tmp_path, tmux):
    client, store = _client(tmp_path, tmux)
    store.add_session(_session())
    _alive_tmux(tmux)
    response = client.post(
        "/api/sessions/ma-1-a-00112233/send", json={"data": "echo hello"}
    )
    assert response.status_code == 200
    out = client.get("/api/sessions/ma-1-a-00112233/output").json()
    assert "hello" in out["output"]


def test_send_to_dead_session_is_409(tmp_path, tmux):
    client, store = _client(tmp_path, tmux)
    store.add_session(_session())
    response = client.post(
        "/api/sessions/ma-1-a-00112233/send", json={"data": "hello"}
    )
    assert response.status_code == 409


def test_send_to_unknown_session_is_404(tmp_path, tmux):
    client, _ = _client(tmp_path, tmux)
    response = client.post("/api/sessions/ghost/send", json={"data":
"hello"})
    assert response.status_code == 404


def test_output_dead_session_is_honest_empty(tmp_path, tmux):
    client, store = _client(tmp_path, tmux)
    store.add_session(_session())
    response = client.get("/api/sessions/ma-1-a-00112233/output")
    assert response.status_code == 200
    assert response.json() == {"output": ""}


def test_terminate_alive_session(tmp_path, tmux):
    client, store = _client(tmp_path, tmux)
    store.add_session(_session())
    _alive_tmux(tmux)
    response = client.post("/api/sessions/ma-1-a-00112233/terminate")
    assert response.status_code == 200
    assert response.json() == {"survived": False}
    assert store.get_session("ma-1-a-00112233").state is LifecycleState.DONE





def _git_repo(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-b", "main", str(repo)],
check=True, capture_output=True)
    (repo / "README.md").write_text("hi", encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", "."], check=True,
capture_output=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-m", "init"],
check=True, capture_output=True)
    return repo


def test_spawn_terminal_end_to_end(tmp_path, tmux):
    repo = _git_repo(tmp_path)
    client, store = _client(tmp_path, tmux)
    assert client.post("/api/projects", json={"path": str(repo),
"name": "demo"}).status_code == 200
    wt = client.post("/api/worktrees", json={"projectId": "demo",
"prompt": "add login"}).json()

    response = client.post(
        "/api/sessions", json={"worktreeId": wt["id"], "type":
"terminal", "name": "shell"}
    )
    assert response.status_code == 200
    body = response.json()
    assert body["type"] == "terminal"

    session = store.get_session(body["id"])
    assert session.state is LifecycleState.WORKING
    assert tmux.has_session(session.tmux_name)


def test_spawn_agent_without_binary_is_400(tmp_path, tmux,
monkeypatch):
    repo = _git_repo(tmp_path)
    client, store = _client(tmp_path, tmux)
    assert client.post("/api/projects", json={"path": str(repo),
"name": "demo"}).status_code == 200
    wt = client.post("/api/worktrees", json={"projectId": "demo",
"prompt": "add login"}).json()

    monkeypatch.setenv("PATH", "")
    response = client.post(
        "/api/sessions", json={"worktreeId": wt["id"], "type":
"agent", "prompt": "hello"}
    )
    assert response.status_code == 400
    assert "not found on PATH" in response.json()["detail"]


def test_terminate_main_session_is_400(tmp_path, tmux):
    client, store = _client(tmp_path, tmux)
    store.add_session(_session(is_main=True))
    response = client.post("/api/sessions/ma-1-a-00112233/terminate")
    assert response.status_code == 400


def test_rename_session(tmp_path, tmux):
    client, store = _client(tmp_path, tmux)
    store.add_session(_session())
    response = client.post("/api/sessions/ma-1-a-00112233/rename", json={"name": "New Name"})
    assert response.status_code == 200
    assert response.json() == {"renamed": "ma-1-a-00112233", "name": "New Name"}
    assert store.get_session("ma-1-a-00112233").name == "New Name"


def test_rename_unknown_session_is_404(tmp_path, tmux):
    client, _ = _client(tmp_path, tmux)
    response = client.post("/api/sessions/ghost/rename", json={"name": "X"})
    assert response.status_code == 404

def test_reorder_session(tmp_path, tmux):
    client, store = _client(tmp_path, tmux)
    store.add_session(_session())
    response = client.post("/api/sessions/ma-1-a-00112233/reorder", json={"sortOrder": 2.5})
    assert response.status_code == 200
    assert response.json() == {"reordered": "ma-1-a-00112233", "sortOrder": 2.5}
    assert client.get("/api/sessions/ma-1-a-00112233").json()["sortOrder"] == 2.5


def test_reorder_unknown_session_is_404(tmp_path, tmux):
    client, _ = _client(tmp_path, tmux)
    response = client.post("/api/sessions/ghost/reorder", json={"sortOrder": 1.0})
    assert response.status_code == 404