import asyncio
import json
import os
import sys

import pytest

from orqa.agents.normalizer import normalize_update
from orqa.daemon.event_pipeline import save_then_broadcast
from orqa.daemon.events import EventBus
from orqa.store.store import Store
from orqa.timeutil import now_iso
from orqa.types import AgentSession, LifecycleState, Project, Worktree, WorktreeStatus

FAKE_AGENT = os.path.join(os.path.dirname(__file__),
"fake_acp_agent.py")
PYTHON = sys.executable


class FakeAgentAdapter:
    """Minimal adapter that spawns the fake agent and speaks
JSON-RPC."""

    def __init__(self):
        self.process = None
        self._request_id = 0
        self._msg_queue = None
        self._reader_task = None

    async def _start(self):
        self.process = await asyncio.create_subprocess_exec(
            PYTHON, FAKE_AGENT,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        self._msg_queue = asyncio.Queue()
        self._reader_task = asyncio.create_task(self._read_loop())

    async def _read_loop(self):
        while True:
            line = await self.process.stdout.readline()
            if not line:
                break
            line = line.decode().strip()
            if not line:
                continue
            try:
                msg = json.loads(line)
                await self._msg_queue.put(msg)
            except json.JSONDecodeError:
                continue

    async def _send_request(self, method, params):
        self._request_id += 1
        req_id = self._request_id
        request = {"jsonrpc": "2.0", "id": req_id, "method": method,
"params": params}
        self.process.stdin.write((json.dumps(request) +
"\n").encode())
        await self.process.stdin.drain()

        while True:
            try:
                msg = await asyncio.wait_for(self._msg_queue.get(),
timeout=0.5)
            except TimeoutError:
                break
            if msg.get("id") == req_id:
                return msg.get("result", {})
            # notification, ignore here

        raise TimeoutError(f"No response for {method}")

    async def initialize(self):
        if self.process is None:
            await self._start()
        result = await self._send_request("initialize", {
            "protocolVersion": 1,
            "clientCapabilities": {"fs": {"readTextFile": True,
"writeTextFile": True}},
            "clientInfo": {"name": "orqa", "version": "0.0.1"},
        })
        from orqa.agents.adapter import InitializeResult
        return InitializeResult.model_validate(result)

    async def new_session(self, cwd):
        result = await self._send_request("session/new", {"cwd":
cwd, "mcpServers": []})
        from orqa.agents.adapter import NewSessionResult
        return NewSessionResult.model_validate(result)

    async def set_mode(self, session_id, mode_id):
        await self._send_request("session/set_mode", {"sessionId":
session_id, "modeId": mode_id})

    async def send_prompt(self, session_id, prompt):
        self._request_id += 1
        req_id = self._request_id
        request = {
            "jsonrpc": "2.0",
            "id": req_id,
            "method": "session/prompt",
            "params": {"sessionId": session_id, "prompt": [{"type":
"text", "text": prompt}]},
        }
        self.process.stdin.write((json.dumps(request) +
"\n").encode())
        await self.process.stdin.drain()

        in_flight = []
        oob = []
        result = None
        while True:
            try:
                msg = await asyncio.wait_for(self._msg_queue.get(),
timeout=0.5)
            except TimeoutError:
                break
            if msg.get("id") == req_id:
                result = msg.get("result", {})
                while True:
                    try:
                        msg2 = await asyncio.wait_for(self._msg_queue.get(), timeout=0.3)
                        update = msg2.get("params", {}).get("update")
                        if update:
                            oob.append(update)
                    except TimeoutError:
                        break
                break
            else:
                update = msg.get("params", {}).get("update")
                if update:
                    in_flight.append(update)

        async def updates_gen():
            for u in in_flight:
                yield u

        async def oob_gen():
            for u in oob:
                yield u

        async def result_coro():
            return PromptTurnOutcome(stop_reason=result.get("stopReason", "end_turn"))

        from orqa.agents.adapter import PromptTurn, PromptTurnOutcome
        return PromptTurn(
            updates=updates_gen(),
            result=result_coro(),
            out_of_band=oob_gen(),
        )

    async def cancel(self, session_id):
        notification = {"jsonrpc": "2.0", "method":
"session/cancel", "params": {"sessionId": session_id}}
        self.process.stdin.write((json.dumps(notification) +
"\n").encode())
        await self.process.stdin.drain()

    async def dispose(self):
        if self.process:
            self.process.terminate()
            await self.process.wait()


# ---------- Fixtures ----------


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
def session(store):
    return store.get_session("sess-1")


@pytest.fixture
def bus():
    return EventBus()


# ---------- Tests ----------


def test_full_pipeline(store, session, bus):
    async def scenario():
        adapter = FakeAgentAdapter()
        await adapter.initialize()
        result = await adapter.new_session("/tmp/wt")
        assert result.session_id == "fake-sess-123"

        await adapter.set_mode(result.session_id, "default")

        turn = await adapter.send_prompt(result.session_id, "fix the bug")

        collected = []
        seq_counter = [store.get_max_seq(session.id)]
        async for raw_update in turn.updates:
            seq_counter[0] += 1
            event = normalize_update(raw_update, session.id,
seq_counter[0])
            if event is not None:
                await save_then_broadcast(event, store, bus)
                collected.append(event)

        outcome = await turn.result
        assert outcome.stop_reason == "end_turn"

        async for raw_update in turn.out_of_band:
            seq_counter[0] += 1
            event = normalize_update(raw_update, session.id, seq_counter[0])
            if event is not None:
                await save_then_broadcast(event, store, bus)
                collected.append(event)

        assert len(collected) == 4, f"Expected 4, got {len(collected)}"

        events = store.get_chat_events(session.id)
        assert len(events) == 4

        # Session is already IDLE after run_turn; no extra transition needed.

        await adapter.dispose()

    asyncio.run(scenario())


def test_fake_agent_speaks_protocol(store, session, bus):
    async def scenario():
        adapter = FakeAgentAdapter()
        init_result = await adapter.initialize()
        assert init_result.agent_info["name"] == "fake-agent"
        assert init_result.agent_capabilities.load_session is False
        await adapter.dispose()

    asyncio.run(scenario())


def test_session_new_returns_id(store, session, bus):
    async def scenario():
        adapter = FakeAgentAdapter()
        await adapter.initialize()
        result = await adapter.new_session("/tmp/wt")
        assert result.session_id == "fake-sess-123"
        await adapter.dispose()

    asyncio.run(scenario())


def test_prompt_streams_updates(store, session, bus):
    async def scenario():
        adapter = FakeAgentAdapter()
        await adapter.initialize()
        result = await adapter.new_session("/tmp/wt")
        await adapter.set_mode(result.session_id, "default")
        turn = await adapter.send_prompt(result.session_id, "fix the bug")

        in_flight = []
        async for u in turn.updates:
            in_flight.append(u)
        outcome = await turn.result
        oob = []
        async for u in turn.out_of_band:
            oob.append(u)

        assert len(in_flight) == 3
        assert outcome.stop_reason == "end_turn"
        assert len(oob) == 1
        assert oob[0]["content"]["text"] == "Post-turn update"
        await adapter.dispose()

    asyncio.run(scenario())


def test_cancel_does_not_crash(store, session, bus):
    async def scenario():
        adapter = FakeAgentAdapter()
        await adapter.initialize()
        result = await adapter.new_session("/tmp/wt")
        await adapter.cancel(result.session_id)
        await adapter.dispose()

    asyncio.run(scenario())
