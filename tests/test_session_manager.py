import asyncio
from unittest.mock import AsyncMock

import pytest

from orqa.agents.adapter import NewSessionResult
from orqa.services.session_manager import create_agent_session
from orqa.store.store import Store
from orqa.timeutil import now_iso
from orqa.types import AgentSession, LifecycleState, Project, Worktree, WorktreeStatus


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



from orqa.services.session_manager import deliver_rules, find_rules_file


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