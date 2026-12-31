from pathlib import Path

from orqa.agents.adapter import AgentAdapter, NewSessionResult
from orqa.store.store import Store
from orqa.timeutil import now_iso
from orqa.types import AgentSession, LifecycleState


async def create_agent_session(
    adapter: AgentAdapter,
    store: Store,
    session: AgentSession,
    worktree_path: str,
) -> AgentSession:
    """Create an ACP session, save its ID, and set mode to 'default'.

    Returns the updated session with acp_session_id filled in.
    Raises if session/new or set_mode fails.
    """
    # 1. Create the session on the agent side.
    result: NewSessionResult = await adapter.new_session(cwd=worktree_path)

    # 2. Save the acp_session_id to the database immediately.
    session.acp_session_id = result.session_id
    session.updated_at = now_iso()
    store.update_session_acp_id(session.id, result.session_id)

    # 3. Set the permission mode to 'default'.
    await adapter.set_mode(session_id=result.session_id, mode_id="default")
    deliver_rules(session, worktree_path, None, store)

    # 4. Mark as idle (ready for prompts).
    session.status = LifecycleState.IDLE
    session.updated_at = now_iso()
    store.update_session_status(session.id, LifecycleState.IDLE)

    return session



def find_rules_file(worktree_path: str, project_path: str | None = None) -> str | None:
    """Find AGENTS.md: worktree root first, then project root.

    Returns the absolute path if found, None otherwise.
    """
    # Check worktree root first (more specific).
    worktree_rules = Path(worktree_path) / "AGENTS.md"
    if worktree_rules.is_file():
        return str(worktree_rules.resolve())

    # Fall back to project root.
    if project_path is not None:
        project_rules = Path(project_path) / "AGENTS.md"
        if project_rules.is_file():
            return str(project_rules.resolve())

    return None


def deliver_rules(
    session: AgentSession,
    worktree_path: str,
    project_path: str | None,
    store: Store,
) -> str | None:
    """Read AGENTS.md and record rules_source. Return content or None.

    Does NOT send the rules to the agent — the caller prepends the
    returned content to the first user prompt.
    """
    rules_path = find_rules_file(worktree_path, project_path)

    session.rules_source = rules_path
    store.update_session_rules_source(session.id, rules_path)

    if rules_path is None:
        return None

    return Path(rules_path).read_text(encoding="utf-8")