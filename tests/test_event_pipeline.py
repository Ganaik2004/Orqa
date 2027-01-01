import asyncio
import uuid

import pytest

from orqa.daemon.event_pipeline import save_then_broadcast
from orqa.daemon.events import EventBus
from orqa.store.store import Store
from orqa.timeutil import now_iso
from orqa.types import ChatEvent, ChatEventType


@pytest.fixture
def store(tmp_path, monkeypatch):
    monkeypatch.setenv("ORQA_HOME", str(tmp_path / "data"))
    s = Store()
    # Create project and worktree for FK constraints.
    from orqa.types import Project, Worktree, WorktreeStatus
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
    # Create a session.
    from orqa.types import AgentSession, LifecycleState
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
def bus():
    return EventBus()


@pytest.fixture
def event():
    return ChatEvent(
        id=str(uuid.uuid4()),
        session_id="sess-1",
        seq=1,
        rev=1,
        type=ChatEventType.AGENT_MESSAGE,
        content={"text": "Hello"},
        delivery_state=None,
        created_at=now_iso(),
    )


def test_save_then_broadcast_saves_to_db(store, bus, event):
    async def scenario():
        await save_then_broadcast(event, store, bus)

    asyncio.run(scenario())
    from_db = store.get_chat_event("sess-1", 1)
    assert from_db is not None
    assert from_db.content["text"] == "Hello"


def test_save_then_broadcast_broadcasts(store, bus, event):
    async def scenario():
        await save_then_broadcast(event, store, bus)

    asyncio.run(scenario())
    assert bus.pending_count == 1


def test_save_before_broadcast_order(store, bus, event):
    """Verify save happens before broadcast."""
    order = []
    original_add = store.add_chat_event

    def tracked_add(e):
        order.append("save")
        original_add(e)

    store.add_chat_event = tracked_add

    # Track broadcast by wrapping publish.
    original_publish = bus.publish

    def tracked_publish(e):
        order.append("broadcast")
        original_publish(e)

    bus.publish = tracked_publish

    async def scenario():
        await save_then_broadcast(event, store, bus)

    asyncio.run(scenario())
    assert order == ["save", "broadcast"]


def test_save_then_broadcast_updates_existing(store, bus, event):
    """If seq already exists, bump rev and update."""
    async def scenario():
        await save_then_broadcast(event, store, bus)
        # Same seq, new content.
        event2 = ChatEvent(
            id=event.id,
            session_id="sess-1",
            seq=1,
            rev=1,
            type=ChatEventType.AGENT_MESSAGE,
            content={"text": "Hello updated"},
            delivery_state=None,
            created_at=now_iso(),
        )
        await save_then_broadcast(event2, store, bus)

    asyncio.run(scenario())
    from_db = store.get_chat_event("sess-1", 1)
    assert from_db.content["text"] == "Hello updated"
    assert from_db.rev == 2


def test_save_then_broadcast_new_event_different_seq(store, bus):
    """Different seq = new row."""
    event1 = ChatEvent(
        id=str(uuid.uuid4()), session_id="sess-1", seq=1, rev=1,
        type=ChatEventType.AGENT_MESSAGE, content={"text": "First"},
        delivery_state=None, created_at=now_iso(),
    )
    event2 = ChatEvent(
        id=str(uuid.uuid4()), session_id="sess-1", seq=2, rev=1,
        type=ChatEventType.AGENT_MESSAGE, content={"text":
"Second"},
        delivery_state=None, created_at=now_iso(),
    )

    async def scenario():
        await save_then_broadcast(event1, store, bus)
        await save_then_broadcast(event2, store, bus)

    asyncio.run(scenario())
    events = store.get_chat_events("sess-1")
    assert len(events) == 2
    assert events[0].content["text"] == "First"
    assert events[1].content["text"] == "Second"