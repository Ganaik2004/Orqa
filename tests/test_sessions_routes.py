import time

from fastapi.testclient import TestClient

from orqa.daemon.app import build_app
from orqa.store.store import Store
from orqa.types import AgentSession, LifecycleState


def _client(tmp_path):
    store = Store(db_path=tmp_path / "t.db")
    app = build_app(store=store, version="0.0.1", port=7421, started_at=time.monotonic())
    return TestClient(app), store


def _seed(store):
    store.conn.execute(
        "INSERT INTO projects (id, name, repoPath, prefix, defaultBranch, createdAt, hidden, nextWorktreeNum) "
        "VALUES ('p1', 'p1', '/tmp/p1', 'px', NULL, '2024-01-01T00:00:00.000Z', 0, 1)"
    )
    store.conn.execute(
        "INSERT INTO worktrees (id, projectId, name, branch, baseBranch, path, status, createdAt) "
        "VALUES ('ma-1', 'p1', NULL, 'main', 'main', '/tmp/worktrees/ma-1', 'active', '2024-01-01T00:00:00.000Z')"
    )
    store.conn.commit()


def _session(sid="ma-1-a-00112233", status=LifecycleState.WORKING, **overrides):
    base = dict(
        id=sid,
        worktree_id="ma-1",
        project_id="p1",
        name="Agent 1",
        cli="claude",
        status=status,
        created_at="2024-01-01T00:00:00.000Z",
        updated_at="2024-01-01T00:00:00.000Z",
        last_activity_at="2024-01-01T00:00:00.000Z",
    )
    base.update(overrides)
    return AgentSession(**base)


def test_list_sessions(tmp_path):
    client, store = _client(tmp_path)
    _seed(store)
    store.add_session(_session())
    store.add_session(_session(sid="ma-1-a-99aabbcc"))
    listing = client.get("/api/sessions")
    assert listing.status_code == 200
    assert len(listing.json()) == 2


def test_get_known_and_unknown(tmp_path):
    client, store = _client(tmp_path)
    _seed(store)
    store.add_session(_session())
    assert client.get("/api/sessions/ma-1-a-00112233").status_code == 200
    assert client.get("/api/sessions/ghost").status_code == 404


def test_rename_session(tmp_path):
    client, store = _client(tmp_path)
    _seed(store)
    store.add_session(_session())
    response = client.post("/api/sessions/ma-1-a-00112233/rename", json={"name": "New Name"})
    assert response.status_code == 200
    assert response.json() == {"renamed": "ma-1-a-00112233", "name": "New Name"}
    assert store.get_session("ma-1-a-00112233").name == "New Name"


def test_rename_unknown_session_is_404(tmp_path):
    client, _ = _client(tmp_path)
    response = client.post("/api/sessions/ghost/rename", json={"name": "X"})
    assert response.status_code == 404