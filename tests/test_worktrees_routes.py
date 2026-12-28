import subprocess
import time
import uuid

import pytest
from fastapi.testclient import TestClient

from orqa.daemon.app import build_app
from orqa.proc.tmux import Tmux
from orqa.store.store import Store
from orqa.types import LifecycleState


@pytest.fixture
def tmux():
    t = Tmux.with_socket(f"orqa-wtr-{uuid.uuid4().hex[:8]}")
    yield t
    t.kill_server()


def _client(tmp_path, tmux):
    store = Store(db_path=tmp_path / "t.db")
    app = build_app(store=store, tmux=tmux, version="0.0.1",
port=7421, started_at=time.monotonic())
    return TestClient(app), store


def _seed_project(store, project_id="p1"):
    if store.get_project(project_id) is not None:
        return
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


def test_list_worktrees(tmp_path, tmux):
    client, store = _client(tmp_path, tmux)
    _seed_worktree(store, "ma-1")
    _seed_worktree(store, "ma-2")
    listing = client.get("/api/worktrees")
    assert listing.status_code == 200
    assert {w["id"] for w in listing.json()} == {"ma-1", "ma-2"}


def test_list_filter_by_project(tmp_path, tmux):
    client, store = _client(tmp_path, tmux)
    _seed_worktree(store, "ma-1", "p1")
    _seed_worktree(store, "ma-2", "p2")
    listing = client.get("/api/worktrees", params={"project": "p1"})
    assert [w["id"] for w in listing.json()] == ["ma-1"]


def test_info_known_and_unknown(tmp_path, tmux):
    client, store = _client(tmp_path, tmux)
    _seed_worktree(store, "ma-1")
    assert client.get("/api/worktrees/ma-1").status_code == 200
    assert client.get("/api/worktrees/nope").status_code == 404


def test_create_worktree_end_to_end(tmp_path, tmux):
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-b", "main", str(repo)],
check=True, capture_output=True)
    (repo / "README.md").write_text("hi", encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", "."], check=True,
capture_output=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-m", "init"],
check=True, capture_output=True)

    client, store = _client(tmp_path, tmux)
    added = client.post("/api/projects", json={"path": str(repo), "name": "demo"})
    assert added.status_code == 200

    response = client.post("/api/worktrees", json={"projectId": "demo", "prompt": "add login"})
    assert response.status_code == 200
    body = response.json()
    assert body["projectId"] == "demo"
    assert body["branch"] != "main"

    worktrees = store.get_worktrees_for_project("demo")
    assert len(worktrees) == 1
    sessions = store.get_sessions_for_project("demo")
    assert len(sessions) == 1
    assert sessions[0].state is LifecycleState.WORKING


def test_create_unknown_project_is_404(tmp_path, tmux):
    client, _ = _client(tmp_path, tmux)
    response = client.post("/api/worktrees", json={"projectId": "ghost", "prompt": "x"})
    assert response.status_code == 404

def test_rename_and_done_and_remove(tmp_path, tmux):
    client, store = _client(tmp_path, tmux)
    _seed_worktree(store, "ma-1")

    renamed = client.post("/api/worktrees/ma-1/rename",
json={"name": "New Name"})
    assert renamed.status_code == 200
    assert renamed.json()["name"] == "New Name"

    done = client.post("/api/worktrees/ma-1/done")
    assert done.status_code == 200

    removed = client.delete("/api/worktrees/ma-1")
    assert removed.status_code == 200
    assert client.get("/api/worktrees/ma-1").status_code == 404


def test_rename_unknown_is_404(tmp_path, tmux):
    client, store = _client(tmp_path, tmux)
    response = client.post("/api/worktrees/ghost/rename",
json={"name": "X"})
    assert response.status_code == 404


def test_done_marks_sessions(tmp_path, tmux):
    from orqa.types import Channel, Session, SessionType

    client, store = _client(tmp_path, tmux)
    _seed_worktree(store, "ma-1")
    store.add_session(
        Session(
            id="ma-1-a-00112233", worktree_id="ma-1", project_id="p1",
            is_main=False, sort_order=1.0, type=SessionType.AGENT,
            name="Agent 1", tmux_name="orqa-ma-1-a-00112233",
            use_tmux=True, channel=Channel.TMUX, state=LifecycleState.WORKING,
            last_transition_at="2024-01-01T00:00:00.000Z",
        )
    )
    store.add_session(
        Session(
            id="ma-1-t-00112233", worktree_id="ma-1", project_id="p1",
            is_main=True, sort_order=2.0, type=SessionType.TERMINAL,
            name="main", tmux_name="orqa-ma-1-t-00112233",
            use_tmux=True, channel=Channel.TMUX, state=LifecycleState.WORKING,
            last_transition_at="2024-01-01T00:00:00.000Z",
        )
    )

    response = client.post("/api/worktrees/ma-1/done")
    assert response.status_code == 200
    assert response.json() == {"ok": True, "updated": 1, "terminalsReleased": 1}
    assert store.get_session("ma-1-a-00112233").state is LifecycleState.DONE
    assert store.get_session("ma-1-t-00112233").state is LifecycleState.EXITED


def test_reorder_worktree(tmp_path, tmux):
    client, store = _client(tmp_path, tmux)
    _seed_worktree(store, "ma-1")
    response = client.post("/api/worktrees/ma-1/reorder", json={"sortOrder": 2.5})
    assert response.status_code == 200
    assert response.json() == {"reordered": "ma-1", "sortOrder": 2.5}
    assert client.get("/api/worktrees/ma-1").json()["sortOrder"] == 2.5


def test_reorder_unknown_worktree_is_404(tmp_path, tmux):
    client, _ = _client(tmp_path, tmux)
    response = client.post("/api/worktrees/ghost/reorder", json={"sortOrder": 1.0})
    assert response.status_code == 404