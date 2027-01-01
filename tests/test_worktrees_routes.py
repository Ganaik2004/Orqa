import subprocess
import time

from fastapi.testclient import TestClient

from orqa.agents.adapter import NewSessionResult, PromptTurn, PromptTurnOutcome
from orqa.daemon.app import build_app
from orqa.errors import CliError
from orqa.store.store import Store
from orqa.types import AgentSession, ChatEventType, LifecycleState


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


class _FakeAdapter:
    """In-memory adapter double: no subprocess, one canned agent reply."""

    def __init__(self, fail: bool = False):
        self.fail = fail
        self.prompts: list[tuple[str, str]] = []

    async def initialize(self):
        if self.fail:
            raise CliError("Could not find 'cmd' on PATH")
        return None

    async def new_session(self, cwd):
        return NewSessionResult(session_id="acp-1")

    async def set_mode(self, session_id, mode_id):
        return None

    async def send_prompt(self, session_id, prompt):
        self.prompts.append((session_id, prompt))

        async def updates():
            yield {"sessionUpdate": "agent_message_chunk", "content": {"type": "text", "text": "Hi"}}

        async def result():
            return PromptTurnOutcome(stop_reason="end_turn")

        return PromptTurn(updates=updates(), result=result())

    async def cancel(self, session_id):
        return None


def test_create_worktree_with_prompt_starts_agent_and_turn(tmp_path, monkeypatch):
    repo = _git_repo(tmp_path)
    monkeypatch.setenv("ORQA_HOME", str(tmp_path / "data"))
    store = Store(db_path=tmp_path / "t.db")
    app = build_app(store=store, version="0.0.1", port=7421, started_at=time.monotonic())
    adapter = _FakeAdapter()
    app.state.adapter_factory = lambda: adapter

    with TestClient(app) as client:
        added = client.post("/api/projects", json={"path": str(repo), "name": "demo"})
        assert added.status_code == 200

        response = client.post("/api/worktrees", json={"projectId": "demo", "prompt": "add login"})
        assert response.status_code == 200
        body = response.json()
        assert body["projectId"] == "demo"
        assert body["branch"] != "main"
        assert len(store.get_worktrees_for_project("demo")) == 1

        sessions = store.get_sessions_for_project("demo")
        assert len(sessions) == 1
        session_id = sessions[0].id
        assert session_id in app.state.adapters

        deadline = time.time() + 5
        while time.time() < deadline and store.get_session(session_id).status != LifecycleState.IDLE:
            time.sleep(0.02)
        assert store.get_session(session_id).status == LifecycleState.IDLE

        events = store.get_chat_events(session_id)
        assert [e.type for e in events] == [ChatEventType.USER_MESSAGE, ChatEventType.AGENT_MESSAGE]
        assert events[0].content["text"] == "add login"
        assert events[1].content["text"] == "Hi"
        assert adapter.prompts == [("acp-1", "add login")]


def test_create_worktree_agent_spawn_failure_marks_exited(tmp_path, monkeypatch):
    repo = _git_repo(tmp_path)
    monkeypatch.setenv("ORQA_HOME", str(tmp_path / "data"))
    store = Store(db_path=tmp_path / "t.db")
    app = build_app(store=store, version="0.0.1", port=7421, started_at=time.monotonic())
    app.state.adapter_factory = lambda: _FakeAdapter(fail=True)

    with TestClient(app) as client:
        client.post("/api/projects", json={"path": str(repo), "name": "demo"})
        response = client.post("/api/worktrees", json={"projectId": "demo", "prompt": "add login"})
        assert response.status_code == 200
        sessions = store.get_sessions_for_project("demo")
        assert len(sessions) == 1
        assert sessions[0].status == LifecycleState.EXITED
        assert "Could not find 'cmd'" in sessions[0].exit_reason
        assert sessions[0].id not in app.state.adapters


def test_create_worktree_without_prompt_creates_no_session(tmp_path, monkeypatch):
    repo = _git_repo(tmp_path)
    client, store = _client(tmp_path, monkeypatch)
    client.post("/api/projects", json={"path": str(repo), "name": "demo"})
    response = client.post("/api/worktrees", json={"projectId": "demo"})
    assert response.status_code == 200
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