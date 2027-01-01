import asyncio
from pathlib import Path

from orqa.agents.adapter import AgentAdapter, NewSessionResult
from orqa.agents.normalizer import normalize_update
from orqa.daemon.event_pipeline import save_then_broadcast
from orqa.daemon.events import EventBus
from orqa.store.store import Store
from orqa.timeutil import now_iso
from orqa.types import AgentSession, ChatEvent, LifecycleState

# Valid status transitions: {current: [allowed_next]}
VALID_TRANSITIONS: dict[LifecycleState, list[LifecycleState]] = {
    LifecycleState.NOT_STARTED: [LifecycleState.IDLE],
    LifecycleState.IDLE: [LifecycleState.WORKING, LifecycleState.EXITED],
    LifecycleState.WORKING: [LifecycleState.IDLE, LifecycleState.WAITING_FOR_HUMAN, LifecycleState.EXITED],
    LifecycleState.WAITING_FOR_HUMAN: [LifecycleState.WORKING, LifecycleState.EXITED],
    LifecycleState.DONE: [],  # terminal state
    LifecycleState.EXITED: [],  # terminal state
}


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
    transition_status(store, session.id, LifecycleState.IDLE)
    session.status = LifecycleState.IDLE
    session.updated_at = now_iso()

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


def valid_transition(current: LifecycleState, new: LifecycleState) -> bool:
    """Check if transitioning from current to new is allowed."""
    return new in VALID_TRANSITIONS.get(current, [])


def transition_status(
    store: Store,
    session_id: str,
    new_status: LifecycleState,
    exit_reason: str | None = None,
) -> bool:
    """Transition a session's status. Returns True if successful.

    This is the ONLY function that should call store.update_session_status().
    All other code should call this function instead.
    """
    session = store.get_session(session_id)
    if session is None:
        return False
    if not valid_transition(session.status, new_status):
        return False
    return store.update_session_status(session_id, new_status, exit_reason)


async def run_turn(
    adapter: AgentAdapter,
    store: Store,
    session: AgentSession,
    prompt: str,
    bus: EventBus,
) -> list[ChatEvent]:
    """Send a prompt, collect streamed events, update status.

    Returns the list of raw updates collected.
    (normalize + save + broadcast will be added in P12.8/P12.9.)
    """
    # 1. Mark status as working.
    transition_status(store, session.id, LifecycleState.WORKING)
    session.status = LifecycleState.WORKING

    # 2. Send the prompt (returns immediately).
    turn = await adapter.send_prompt(session.id, prompt)

    # 3. Collect updates as they arrive.
    collected = []
    seq_counter = [store.get_max_seq(session.id)]
    async for raw_update in turn.updates:
        seq_counter[0] += 1
        event = normalize_update(raw_update, session.id, seq_counter[0])
        if event is not None:
            await save_then_broadcast(event, store, bus)
            collected.append(event)
    # 4. Wait for the turn to complete.
    await turn.result

    if turn.out_of_band is not None:
        while True:
            try:
                raw_update = await asyncio.wait_for(
                    turn.out_of_band.__anext__(), timeout=0.1
                )
            except (TimeoutError, StopAsyncIteration):
                break
            seq_counter[0] += 1
            event = normalize_update(raw_update, session.id, seq_counter[0])
            if event is not None:
                await save_then_broadcast(event, store, bus)
                collected.append(event)

    # 5. Mark status as idle.
    transition_status(store, session.id, LifecycleState.IDLE)
    session.status = LifecycleState.IDLE
    session.updated_at = now_iso()

    return collected








































































