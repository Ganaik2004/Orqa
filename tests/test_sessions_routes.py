from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

from orqa.agents.adapter import PromptTurn, PromptTurnOutcome
from orqa.daemon.app import build_app
from orqa.daemon.events import EventBus
from orqa.store.store import Store
from orqa.timeutil import now_iso
from orqa.types import AgentSession, LifecycleState, Project, Worktree, WorktreeStatus


@pytest.fixture
def store(tmp_path, monkeypatch):
    monkeypatch.setenv("ORQA_HOME", str(tmp_path / "data"))
    s = Store()
    project = Project(
        id="proj-1", name="test", repo_path="/tmp/repo",
prefix="TP",
        default_branch="main", created_at=now_iso(),
    )
    s.add_project(project)
    worktree = Worktree(
        id="wt-1", project_id="proj-1", name="wt", branch="main",
        base_branch="main", path="/tmp/wt",
status=WorktreeStatus.ACTIVE,
        created_at=now_iso(),
    )
    s.add_worktree(worktree)
    session = AgentSession(
        id="sess-1", worktree_id="wt-1", project_id="proj-1",
        name="test", cli="command-code", status=LifecycleState.IDLE,
        acp_session_id=None, pid=None, rules_source=None,
exit_reason=None,
        created_at=now_iso(), updated_at=now_iso(),
last_activity_at=now_iso(),
    )
    s.add_session(session)
    return s


@pytest.fixture
def mock_adapter():
    adapter = AsyncMock()

    async def fake_updates():
        yield {"sessionUpdate": "agent_message_chunk", "content":
{"type": "text", "text": "hello"}}

    async def fake_result():
        return PromptTurnOutcome(stop_reason="end_turn")

    async def fake_oob():
        return
        yield

    adapter.send_prompt.return_value = PromptTurn(
        updates=fake_updates(),
        result=fake_result(),
        out_of_band=fake_oob(),
    )
    return adapter


@pytest.fixture
def client(store, mock_adapter):
    app = build_app(store=store, version="0.0.1", port=7421,
started_at=0.0)
    app.state.adapters = {"sess-1": mock_adapter}
    app.state.bus = EventBus()
    return TestClient(app)


def test_send_message_returns_accepted(client):
    resp = client.post("/api/sessions/sess-1/messages",
json={"text": "fix the bug"})
    assert resp.status_code == 200
    assert resp.json()["status"] == "accepted"


def test_send_message_404_for_unknown_session(client):
    resp = client.post("/api/sessions/nope/messages", json={"text":
"hi"})
    assert resp.status_code == 404


def test_send_message_503_without_adapter(client):
    client.app.state.adapters = {}
    resp = client.post("/api/sessions/sess-1/messages",
json={"text": "hi"})
    assert resp.status_code == 503


def test_get_events_returns_list(client):
    resp = client.get("/api/sessions/sess-1/events")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


def test_get_events_after_send(client):
    client.post("/api/sessions/sess-1/messages", json={"text": "fix the bug"})
    resp = client.get("/api/sessions/sess-1/events")
    assert resp.status_code == 200
    events = resp.json()
    assert len(events) >= 1


def test_get_events_pagination(client):
    client.post("/api/sessions/sess-1/messages", json={"text": "fix the bug"})
    resp = client.get("/api/sessions/sess-1/events?after_seq=0&limit=1")
    assert resp.status_code == 200
    events = resp.json()
    assert len(events) <= 1


def test_get_events_404_for_unknown_session(client):
    resp = client.get("/api/sessions/nope/events")
    assert resp.status_code == 404