import subprocess
import time

from fastapi.testclient import TestClient

from orqa.daemon.app import build_app
from orqa.store.store import Store


def _git_repo(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-b", "main", str(repo)], check=True, capture_output=True)
    (repo / "README.md").write_text("hi", encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", "."], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-m", "init"], check=True, capture_output=True)
    return repo


def _client(tmp_path) -> TestClient:
    store = Store(db_path=tmp_path / "t.db")
    app = build_app(store=store, version="0.0.1", port=7421, started_at=time.monotonic())
    return TestClient(app)


def test_add_then_list(tmp_path):
    repo = _git_repo(tmp_path)
    client = _client(tmp_path)
    response = client.post("/api/projects", json={"path": str(repo), "name": "demo"})
    assert response.status_code == 200
    body = response.json()
    assert body["id"] == "demo"

    listing = client.get("/api/projects")
    assert listing.status_code == 200
    assert [p["id"] for p in listing.json()] == ["demo"]


def test_add_non_git_path_is_400(tmp_path):
    client = _client(tmp_path)
    response = client.post("/api/projects", json={"path": str(tmp_path), "name": "demo"})
    assert response.status_code == 400


def test_add_duplicate_path_is_409(tmp_path):
    repo = _git_repo(tmp_path)
    client = _client(tmp_path)
    client.post("/api/projects", json={"path": str(repo), "name": "demo"})
    response = client.post("/api/projects", json={"path": str(repo), "name": "other"})
    assert response.status_code == 409


def test_add_missing_path_in_body_is_422(tmp_path):
    response = _client(tmp_path).post("/api/projects", json={"name": "demo"})
    assert response.status_code == 422


def test_add_nonexistent_path_is_400(tmp_path):
    response = _client(tmp_path).post(
        "/api/projects", json={"path": str(tmp_path / "nope"), "name": "demo"}
    )
    assert response.status_code == 400


def test_info_known_and_unknown(tmp_path):
    repo = _git_repo(tmp_path)
    client = _client(tmp_path)
    client.post("/api/projects", json={"path": str(repo), "name": "demo"})
    assert client.get("/api/projects/demo").status_code == 200
    assert client.get("/api/projects/missing").status_code == 404


def test_remove_then_404(tmp_path):
    repo = _git_repo(tmp_path)
    client = _client(tmp_path)
    client.post("/api/projects", json={"path": str(repo), "name": "demo"})
    assert client.delete("/api/projects/demo").status_code == 200
    assert client.get("/api/projects/demo").status_code == 404
    assert client.delete("/api/projects/demo").status_code == 404


def test_list_orders_oldest_first(tmp_path):
    store = Store(db_path=tmp_path / "t.db")
    store.conn.execute(
        "INSERT INTO projects (id, name, repoPath, prefix, defaultBranch, createdAt, hidden, nextWorktreeNum) "
        "VALUES ('older', 'older', '/tmp/a', 'a', NULL, '2024-01-01T00:00:00.000Z', 0, 1)"
    )
    store.conn.execute(
        "INSERT INTO projects (id, name, repoPath, prefix, defaultBranch, createdAt, hidden, nextWorktreeNum) "
        "VALUES ('newer', 'newer', '/tmp/b', 'b', NULL, '2024-02-01T00:00:00.000Z', 0, 1)"
    )
    store.conn.commit()
    app = build_app(store=store, version="0.0.1", port=7421, started_at=time.monotonic())
    client = TestClient(app)
    assert [p["id"] for p in client.get("/api/projects").json()] == ["older", "newer"]


def test_hide_and_unhide_project(tmp_path):
    repo = _git_repo(tmp_path)
    client = _client(tmp_path)
    client.post("/api/projects", json={"path": str(repo), "name": "demo"})
    assert client.patch("/api/projects/demo", json={"hidden": True}).json()["hidden"] is True
    assert client.patch("/api/projects/demo", json={"hidden": False}).json()["hidden"] is False


def test_hide_unknown_project_is_404(tmp_path):
    response = _client(tmp_path).patch("/api/projects/missing", json={"hidden": True})
    assert response.status_code == 404