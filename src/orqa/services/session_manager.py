import asyncio
import uuid
from pathlib import Path

from orqa.agents.adapter import AgentAdapter, NewSessionResult
from orqa.agents.normalizer import normalize_update
from orqa.daemon.event_pipeline import save_then_broadcast
from orqa.daemon.events import EventBus, ServerEvent
from orqa.store.store import Store
from orqa.timeutil import now_iso
from orqa.types import AgentSession, ChatEvent, ChatEventType, LifecycleState

# Valid status transitions: {current: [allowed_next]}
VALID_TRANSITIONS: dict[LifecycleState, list[LifecycleState]] = {
    LifecycleState.NOT_STARTED: [LifecycleState.IDLE ,  LifecycleState.EXITED],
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
    """Save the user's message, stream the agent's reply, finish with status idle.

    Returns every ChatEvent saved during this turn (the user message first).
    """
    # 1. Mark the session working and tell the browser.
    transition_status(store, session.id, LifecycleState.WORKING)
    session.status = LifecycleState.WORKING
    session.updated_at = now_iso()
    bus.publish(ServerEvent(type="session:updated", payload=session.to_wire()))

    # 2. Save the user's message as the first event of this turn.
    collected: list[ChatEvent] = []
    seq_counter = [store.get_max_seq(session.id)]
    seq_counter[0] += 1
    user_event = ChatEvent(
        id=str(uuid.uuid4()),
        session_id=session.id,
        seq=seq_counter[0],
        rev=1,
        type=ChatEventType.USER_MESSAGE,
        content={"text": prompt},
        delivery_state="sent",
        created_at=now_iso(),
    )
    await save_then_broadcast(user_event, store, bus)
    collected.append(user_event)

    streaming: ChatEvent | None = None

    async def close_streaming() -> None:
        """Finish the open agent message: flip streaming to false, save, broadcast."""
        nonlocal streaming
        if streaming is None:
            return
        streaming.content["streaming"] = False
        await save_then_broadcast(streaming, store, bus)
        streaming = None

    async def record(raw_update: dict) -> None:
        """Store one raw ACP update; chunks of one reply share one seq."""
        nonlocal streaming

        if raw_update.get("sessionUpdate") == "agent_message_chunk":
            if streaming is None:
                seq_counter[0] += 1
                streaming = normalize_update(raw_update, session.id, seq_counter[0])
                if streaming is not None:
                    collected.append(streaming)
            else:
                chunk = normalize_update(raw_update, session.id, streaming.seq)
                if chunk is not None:
                    streaming.content["text"] = streaming.content.get("text", "") + chunk.content["text"]
            if streaming is not None:
                await save_then_broadcast(streaming, store, bus)
            return

        await close_streaming()
        candidate = seq_counter[0] + 1
        event = normalize_update(raw_update, session.id, candidate)
        if event is None:
            return
        seq_counter[0] = candidate
        await save_then_broadcast(event, store, bus)
        collected.append(event)

    
    # 3. Send the prompt and record the updates it streams.
    turn = await adapter.send_prompt(session.acp_session_id or session.id, prompt)
    async for raw_update in turn.updates:
        await record(raw_update)

    # 4. The prompt call resolves when the turn ends: close the open message.
    await turn.result
    await close_streaming()

    # 5. Keep updates that arrive after the turn has ended.
    if turn.out_of_band is not None:
        while True:
            try:
                raw_update = await asyncio.wait_for(turn.out_of_band.__anext__(), timeout=0.1)
            except (TimeoutError, StopAsyncIteration):
                break
            await record(raw_update)
    await close_streaming()

    # 6. Mark the session idle and tell the browser.
    transition_status(store, session.id, LifecycleState.IDLE)
    session.status = LifecycleState.IDLE
    session.updated_at = now_iso()
    bus.publish(ServerEvent(type="session:updated", payload=session.to_wire()))

    return collected

async def start_session_for_prompt(
    adapter: AgentAdapter,
    store: Store,
    session: AgentSession,
    worktree_path: str,
    prompt: str,
    bus: EventBus,
) -> asyncio.Task[None] | None:
    """Start a fresh agent session and run its first turn in the background.

    Returns the background turn task, or None when the agent failed to start
    (the session is then marked exited with the real error as its exit reason).
    """
    try:
        await adapter.initialize()
        await create_agent_session(adapter, store, session, worktree_path)
    except Exception as exc:
        _mark_exited(store, session, str(exc), bus)
        return None

    session.updated_at = now_iso()
    bus.publish(ServerEvent(type="session:updated", payload=session.to_wire()))

    first_prompt = prompt
    if session.rules_source:
        rules_text = Path(session.rules_source).read_text(encoding="utf-8")
        first_prompt = f"{rules_text}\n\n{prompt}"

    return asyncio.create_task(_run_turn_task(adapter, store, session, first_prompt, bus))


def _mark_exited(store: Store, session: AgentSession, reason: str, bus: EventBus) -> None:
    transition_status(store, session.id, LifecycleState.EXITED, reason)
    session.status = LifecycleState.EXITED
    session.exit_reason = reason
    session.updated_at = now_iso()
    bus.publish(ServerEvent(type="session:updated", payload=session.to_wire()))


async def _run_turn_task(
    adapter: AgentAdapter,
    store: Store,
    session: AgentSession,
    prompt: str,
    bus: EventBus,
) -> None:
    try:
        await run_turn(adapter=adapter, store=store, session=session, prompt=prompt, bus=bus)
    except Exception as exc:
        _mark_exited(store, session, str(exc), bus)










































