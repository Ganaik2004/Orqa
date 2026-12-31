import subprocess
import time

from fastapi.testclient import TestClient

from orqa.daemon.app import build_app
from orqa.store.store import Store
from orqa.types import AgentSession, LifecycleState


def _git_repo(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-b", "main", str(repo)], check=True, capture_output=True)
    (repo / "README.md").write_text("hi", encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", "."], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-m", "init"], check=True, capture_output=True)
    return repo


def _client(tmp_path, monkeypatch):
    monkeypatch.setenv("ORQA_HOME", str(tmp_path / "data"))
    store = Store(db_path=tmp_path / "t.db")
    app = build_app(store=store, version="0.0.1", port=7421, started_at=time.monotonic())
    return TestClient(app), store


def _seed_project(store, project_id="p1"):
    if store.get_project(project_id) is not None:
        return
    store.conn.execute(
        "INSERT INTO projects (id, name, repoPath, prefix, defaultBranch, createdAt, hidden, nextWorktreeNum) "
        "VALUES (?, ?, ?, ?, NULL, '2024-01-01T00:00:00.000Z', 0, 1)",
        (project_id, project_id, f"/tmp/{project_id}", "px"),
    )
    store.conn.commit()


def _seed_worktree(store, wid="ma-1", project="p1"):
    _seed_project(store, project)
    store.conn.execute(
        "INSERT INTO worktrees (id, projectId, name, branch, baseBranch, path, status, createdAt) "
        "VALUES (?, ?, NULL, 'main', 'main', ?, 'active', '2024-01-01T00:00:00.000Z')",
        (wid, project, f"/tmp/worktrees/{wid}"),
    )
    store.conn.commit()


def test_list_worktrees(tmp_path, monkeypatch):
    client, store = _client(tmp_path, monkeypatch)
    _seed_worktree(store, "ma-1")
    _seed_worktree(store, "ma-2")
    listing = client.get("/api/worktrees")
    assert listing.status_code == 200
    assert {w["id"] for w in listing.json()} == {"ma-1", "ma-2"}


def test_list_filter_by_project(tmp_path, monkeypatch):
    client, store = _client(tmp_path, monkeypatch)
    _seed_worktree(store, "ma-1", "p1")
    _seed_worktree(store, "ma-2", "p2")
    listing = client.get("/api/worktrees", params={"project": "p1"})
    assert [w["id"] for w in listing.json()] == ["ma-1"]


def test_info_known_and_unknown(tmp_path, monkeypatch):
    client, store = _client(tmp_path, monkeypatch)
    _seed_worktree(store, "ma-1")
    assert client.get("/api/worktrees/ma-1").status_code == 200
    assert client.get("/api/worktrees/nope").status_code == 404


def test_create_worktree_end_to_end(tmp_path, monkeypatch):
    repo = _git_repo(tmp_path)
    client, store = _client(tmp_path, monkeypatch)
    added = client.post("/api/projects", json={"path": str(repo), "name": "demo"})
    assert added.status_code == 200

    response = client.post("/api/worktrees", json={"projectId": "demo", "prompt": "add login"})
    assert response.status_code == 200
    body = response.json()
    assert body["projectId"] == "demo"
    assert body["branch"] != "main"

    worktrees = store.get_worktrees_for_project("demo")
    assert len(worktrees) == 1
    # P11: the agent engine is not built yet, so no session is created here.
    assert store.get_sessions_for_project("demo") == []


def test_create_unknown_project_is_404(tmp_path, monkeypatch):
    client, _ = _client(tmp_path, monkeypatch)
    response = client.post("/api/worktrees", json={"projectId": "ghost", "prompt": "x"})
    assert response.status_code == 404


def test_rename_and_done_and_remove(tmp_path, monkeypatch):
    client, store = _client(tmp_path, monkeypatch)
    _seed_worktree(store, "ma-1")

    renamed = client.post("/api/worktrees/ma-1/rename", json={"name": "New Name"})
    assert renamed.status_code == 200
    assert renamed.json()["name"] == "New Name"

    done = client.post("/api/worktrees/ma-1/done")
    assert done.status_code == 200
    assert done.json() == {"ok": True, "updated": 0}

    removed = client.delete("/api/worktrees/ma-1")
    assert removed.status_code == 200
    assert client.get("/api/worktrees/ma-1").status_code == 404


def test_rename_unknown_is_404(tmp_path, monkeypatch):
    client, _ = _client(tmp_path, monkeypatch)
    response = client.post("/api/worktrees/ghost/rename", json={"name": "X"})
    assert response.status_code == 404


def test_done_marks_sessions(tmp_path, monkeypatch):
    client, store = _client(tmp_path, monkeypatch)
    _seed_worktree(store, "ma-1")
    store.add_session(
        AgentSession(
            id="ma-1-a-00112233", worktree_id="ma-1", project_id="p1",
            name="Agent 1", cli="claude", status=LifecycleState.WORKING,
            created_at="2024-01-01T00:00:00.000Z",
            updated_at="2024-01-01T00:00:00.000Z",
            last_activity_at="2024-01-01T00:00:00.000Z",
        )
    )

    response = client.post("/api/worktrees/ma-1/done")
    assert response.status_code == 200
    assert response.json() == {"ok": True, "updated": 1}
    assert store.get_session("ma-1-a-00112233").status is LifecycleState.DONE