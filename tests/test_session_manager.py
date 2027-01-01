import asyncio
from unittest.mock import AsyncMock

import pytest

from orqa.agents.adapter import NewSessionResult, PromptTurn, PromptTurnOutcome
from orqa.services.session_manager import create_agent_session, deliver_rules, find_rules_file, run_turn, start_session_for_prompt, transition_status, valid_transition
from orqa.store.store import Store
from orqa.timeutil import now_iso
from orqa.types import AgentSession, ChatEventType, LifecycleState, Project, Worktree, WorktreeStatus


@pytest.fixture
def mock_adapter():
    adapter = AsyncMock()
    adapter.new_session.return_value = NewSessionResult(session_id="sess_test_123")
    adapter.set_mode.return_value = None
    return adapter


@pytest.fixture
def store(tmp_path, monkeypatch):
    monkeypatch.setenv("ORQA_HOME", str(tmp_path / "data"))
    s = Store()
    project = Project(
        id="proj-1",
        name="test-project",
        repo_path="/tmp/repo",
        prefix="TP",
        default_branch="main",
        created_at=now_iso(),
    )
    s.add_project(project)
    worktree = Worktree(
        id="wt-1",
        project_id="proj-1",
        name="test-worktree",
        branch="main",
        base_branch="main",
        path="/tmp/worktree",
        status=WorktreeStatus.ACTIVE,
        created_at=now_iso(),
    )
    s.add_worktree(worktree)
    return s


@pytest.fixture
def session(store):
    s = AgentSession(
        id="session-1",
        worktree_id="wt-1",
        project_id="proj-1",
        name="test-session",
        cli="command-code",
        status=LifecycleState.IDLE,
        acp_session_id=None,
        pid=None,
        rules_source=None,
        exit_reason=None,
        created_at=now_iso(),
        updated_at=now_iso(),
        last_activity_at=now_iso(),
    )
    store.add_session(s)
    return s

@pytest.fixture
def bus():
    from orqa.daemon.events import EventBus
    return EventBus()


def test_create_agent_session_saves_acp_id(mock_adapter, store, session):
    async def scenario():
        result = await create_agent_session(
            adapter=mock_adapter,
            store=store,
            session=session,
            worktree_path="/tmp/worktree",
        )
        return result

    result = asyncio.run(scenario())
    assert result.acp_session_id == "sess_test_123"
    from_db = store.get_session(session.id)
    assert from_db.acp_session_id == "sess_test_123"


def test_create_agent_session_sets_mode_default(mock_adapter, store, session):
    async def scenario():
        await create_agent_session(
            adapter=mock_adapter,
            store=store,
            session=session,
            worktree_path="/tmp/worktree",
        )

    asyncio.run(scenario())
    mock_adapter.set_mode.assert_called_once_with(
        session_id="sess_test_123", mode_id="default"
    )


def test_create_agent_session_sets_status_idle(mock_adapter, store, session):
    async def scenario():
        result = await create_agent_session(
            adapter=mock_adapter,
            store=store,
            session=session,
            worktree_path="/tmp/worktree",
        )
        return result

    result = asyncio.run(scenario())
    assert result.status == LifecycleState.IDLE


def test_create_agent_session_calls_new_session_with_cwd(mock_adapter, store, session):
    async def scenario():
        await create_agent_session(
            adapter=mock_adapter,
            store=store,
            session=session,
            worktree_path="/my/worktree",
        )

    asyncio.run(scenario())
    mock_adapter.new_session.assert_called_once_with(cwd="/my/worktree")






def test_find_rules_file_in_worktree(tmp_path):
    rules = tmp_path / "AGENTS.md"
    rules.write_text("# Rules", encoding="utf-8")
    result = find_rules_file(str(tmp_path), None)
    assert result == str(rules.resolve())


def test_find_rules_file_falls_back_to_project(tmp_path):
    worktree = tmp_path / "wt"
    worktree.mkdir()
    project = tmp_path
    rules = project / "AGENTS.md"
    rules.write_text("# Rules", encoding="utf-8")
    result = find_rules_file(str(worktree), str(project))
    assert result == str(rules.resolve())


def test_find_rules_file_worktree_wins(tmp_path):
    worktree = tmp_path / "wt"
    worktree.mkdir()
    wt_rules = worktree / "AGENTS.md"
    wt_rules.write_text("worktree rules", encoding="utf-8")
    proj_rules = tmp_path / "AGENTS.md"
    proj_rules.write_text("project rules", encoding="utf-8")
    result = find_rules_file(str(worktree), str(tmp_path))
    assert result == str(wt_rules.resolve())


def test_find_rules_file_returns_none(tmp_path):
    worktree = tmp_path / "wt"
    worktree.mkdir()
    result = find_rules_file(str(worktree), str(tmp_path))
    assert result is None


def test_deliver_rules_returns_content(tmp_path, store, session):
    rules = tmp_path / "AGENTS.md"
    rules.write_text("# Rules\nBe nice.", encoding="utf-8")
    content = deliver_rules(session, str(tmp_path), None, store)
    assert content == "# Rules\nBe nice."
    assert session.rules_source == str(rules.resolve())
    from_db = store.get_session(session.id)
    assert from_db.rules_source == str(rules.resolve())


def test_deliver_rules_returns_none_when_missing(tmp_path, store, session):
    worktree = tmp_path / "wt"
    worktree.mkdir()
    content = deliver_rules(session, str(worktree), str(tmp_path), store)
    assert content is None
    assert session.rules_source is None
    from_db = store.get_session(session.id)
    assert from_db.rules_source is None



# ---------- valid_transition ----------

def test_valid_transition_idle_to_working():
    assert valid_transition(LifecycleState.IDLE, LifecycleState.WORKING) is True


def test_valid_transition_working_to_idle():
    assert valid_transition(LifecycleState.WORKING, LifecycleState.IDLE) is True


def test_valid_transition_working_to_exited():
    assert valid_transition(LifecycleState.WORKING, LifecycleState.EXITED) is True


def test_valid_transition_idle_to_exited():
    assert valid_transition(LifecycleState.IDLE, LifecycleState.EXITED) is True


def test_invalid_transition_exited_to_idle():
    assert valid_transition(LifecycleState.EXITED, LifecycleState.IDLE) is False


def test_invalid_transition_done_to_working():
    assert valid_transition(LifecycleState.DONE, LifecycleState.WORKING) is False


def test_invalid_transition_idle_to_idle():
    assert valid_transition(LifecycleState.IDLE, LifecycleState.IDLE) is False


def test_valid_transition_not_started_to_exited():
    assert valid_transition(LifecycleState.NOT_STARTED, LifecycleState.EXITED) is True


# ---------- transition_status ----------

def test_transition_status_success(store, session):
    # IDLE -> WORKING should succeed.
    result = transition_status(store, session.id, LifecycleState.WORKING)
    assert result is True
    from_db = store.get_session(session.id)
    assert from_db.status == LifecycleState.WORKING


def test_transition_status_invalid(store, session):
    # Force session to EXITED (terminal).
    store.update_session_status(session.id, LifecycleState.EXITED)
    # EXITED -> IDLE should fail.
    result = transition_status(store, session.id, LifecycleState.IDLE)
    assert result is False
    from_db = store.get_session(session.id)
    assert from_db.status == LifecycleState.EXITED


def test_transition_status_missing_session(store):
    result = transition_status(store, "nonexistent", LifecycleState.WORKING)
    assert result is False





def test_run_turn_collects_updates(mock_adapter, store, session , bus):
    async def fake_updates():
        yield {"sessionUpdate": "agent_message_chunk", "content": {"type": "text", "text": "hello"}}
        yield {"sessionUpdate": "agent_message_chunk", "content": {"type": "text", "text": "world"}}

    async def fake_result():
        return PromptTurnOutcome(stop_reason="end_turn")

    mock_adapter.send_prompt.return_value = PromptTurn(
        updates=fake_updates(),
        result=fake_result(),
    )

    async def scenario():
        return  await run_turn(
                adapter=mock_adapter,
                store=store,
                session=session,
                prompt="fix the bug",
                bus=bus,
            )

    collected = asyncio.run(scenario())
    assert len(collected) == 2
    assert collected[0].type == ChatEventType.USER_MESSAGE
    assert collected[0].content["text"] == "fix the bug"
    assert collected[1].type == ChatEventType.AGENT_MESSAGE
    assert collected[1].content["text"] == "helloworld"
    assert collected[1].content["streaming"] is False


def test_run_turn_sets_status_working_then_idle(mock_adapter, store, session , bus):
    async def fake_updates():
        yield {"sessionUpdate": "agent_message_chunk", "content": {"type": "text", "text": "hi"}}

    async def fake_result():
        return PromptTurnOutcome(stop_reason="end_turn")

    mock_adapter.send_prompt.return_value = PromptTurn(
        updates=fake_updates(),
        result=fake_result(),
    )

    async def scenario():
        await run_turn(
                adapter=mock_adapter,
                store=store,
                session=session,
                prompt="fix the bug",
                bus=bus,
            )

    asyncio.run(scenario())
    from_db = store.get_session(session.id)
    assert from_db.status == LifecycleState.IDLE


def test_run_turn_calls_send_prompt_with_prompt(mock_adapter, store, session, bus):
    async def fake_updates():
        yield {"sessionUpdate": "agent_message_chunk", "content": {"type": "text", "text": "hi"}}

    async def fake_result():
        return PromptTurnOutcome(stop_reason="end_turn")

    mock_adapter.send_prompt.return_value = PromptTurn(
        updates=fake_updates(),
        result=fake_result(),
    )

    async def scenario():
        await run_turn(
                adapter=mock_adapter,
                store=store,
                session=session,
                prompt="my prompt text",
                bus=bus,
            )

    asyncio.run(scenario())
    mock_adapter.send_prompt.assert_called_once_with(session.id, "my prompt text")


def test_run_turn_handles_empty_updates(mock_adapter, store, session , bus):
    async def fake_updates():
        return
        yield  # make it an async generator

    async def fake_result():
        return PromptTurnOutcome(stop_reason="end_turn")

    mock_adapter.send_prompt.return_value = PromptTurn(
        updates=fake_updates(),
        result=fake_result(),
    )

    async def scenario():
        collected =  await run_turn(
                adapter=mock_adapter,
                store=store,
                session=session,
                prompt="fix the bug",
                bus=bus,
            )
        return collected

    collected = asyncio.run(scenario())
    assert len(collected) == 1
    assert collected[0].type == ChatEventType.USER_MESSAGE
    assert collected[0].content["text"] == "fix the bug"



def test_run_turn_collects_out_of_band(mock_adapter, store, session, bus):
    async def fake_updates():
        yield {"sessionUpdate": "agent_message_chunk", "content": {"type": "text", "text": "during turn"}}

    async def fake_out_of_band():
        yield {"sessionUpdate": "agent_message_chunk", "content": {"type": "text", "text": "after turn"}}

    async def fake_result():
        return PromptTurnOutcome(stop_reason="end_turn")

    mock_adapter.send_prompt.return_value = PromptTurn(
        updates=fake_updates(),
        result=fake_result(),
        out_of_band=fake_out_of_band(),
    )

    async def scenario():
        return await run_turn(
            adapter=mock_adapter,
            store=store,
            session=session,
            prompt="hello",
            bus=bus,
        )

    collected = asyncio.run(scenario())
    assert len(collected) == 3
    assert collected[0].type == ChatEventType.USER_MESSAGE
    assert collected[1].content["text"] == "during turn"
    assert collected[2].content["text"] == "after turn"


def test_run_turn_aggregates_chunks_into_one_event(mock_adapter, store, session, bus):
    async def fake_updates():
        yield {"sessionUpdate": "agent_message_chunk", "content": {"type": "text", "text": "Hel"}}
        yield {"sessionUpdate": "agent_message_chunk", "content": {"type": "text", "text": "lo"}}

    async def fake_result():
        return PromptTurnOutcome(stop_reason="end_turn")

    mock_adapter.send_prompt.return_value = PromptTurn(
        updates=fake_updates(), result=fake_result(),
    )

    async def scenario():
        await run_turn(
            adapter=mock_adapter, store=store, session=session,
            prompt="fix the bug", bus=bus,
        )

    asyncio.run(scenario())
    events = store.get_chat_events(session.id)
    assert [e.type for e in events] == [ChatEventType.USER_MESSAGE, ChatEventType.AGENT_MESSAGE]
    agent = events[1]
    assert agent.seq == 2
    assert agent.rev == 3
    assert agent.content["text"] == "Hello"
    assert agent.content["streaming"] is False


def test_run_turn_publishes_status_updates(mock_adapter, store, session, bus):
    async def fake_updates():
        return
        yield

    async def fake_result():
        return PromptTurnOutcome(stop_reason="end_turn")

    mock_adapter.send_prompt.return_value = PromptTurn(updates=fake_updates(), result=fake_result())

    async def scenario():
        await run_turn(
            adapter=mock_adapter, store=store, session=session,
            prompt="hello", bus=bus,
        )
        published = []
        while bus.pending_count:
            event = await bus.next_event()
            if event is not None:
                published.append(event)
        return published

    published = asyncio.run(scenario())
    statuses = [e.payload["status"] for e in published if e.type == "session:updated"]
    assert statuses == ["working", "idle"]


def test_start_session_for_prompt_marks_exited_when_start_fails(store, session, bus):
    adapter = AsyncMock()
    adapter.initialize.side_effect = RuntimeError("boom")

    async def scenario():
        return await start_session_for_prompt(
            adapter=adapter,
            store=store,
            session=session,
            worktree_path="/tmp/worktree",
            prompt="hi",
            bus=bus,
        )

    task = asyncio.run(scenario())
    assert task is None
    assert store.get_session(session.id).status == LifecycleState.EXITED
    assert store.get_session(session.id).exit_reason == "boom"