import asyncio
import os
import sys

from orqa.agents.command_code import CommandCodeAdapter

FAKE_AGENT = os.path.join(os.path.dirname(__file__), "fake_acp_agent.py")
PERM_AGENT = os.path.join(os.path.dirname(__file__), "fake_acp_permission_agent.py")


def test_initialize_new_session_and_set_mode_against_fake_agent():
    async def scenario():
        adapter = CommandCodeAdapter(binary=sys.executable, args=[FAKE_AGENT])
        init = await adapter.initialize()
        assert init.agent_info["name"] == "fake-agent"
        new = await adapter.new_session("/tmp/wt")
        assert new.session_id == "fake-sess-123"
        await adapter.set_mode(new.session_id, "default")
        await adapter.dispose()

    asyncio.run(scenario())


def test_send_prompt_streams_updates_and_out_of_band():
    async def scenario():
        adapter = CommandCodeAdapter(binary=sys.executable, args=[FAKE_AGENT])
        await adapter.initialize()
        new = await adapter.new_session("/tmp/wt")
        turn = await adapter.send_prompt(new.session_id, "hello")
        updates = []
        async for update in turn.updates:
            updates.append(update)
        outcome = await turn.result
        assert outcome.stop_reason == "end_turn"
        assert [u["sessionUpdate"] for u in updates] == [
            "agent_message_chunk", "agent_message_chunk", "tool_call",
        ]
        oob = await asyncio.wait_for(turn.out_of_band.__anext__(), timeout=1)
        assert oob["content"]["text"] == "Post-turn update"
        await adapter.dispose()

    asyncio.run(scenario())


def test_permission_request_is_rejected_once():
    async def scenario():
        adapter = CommandCodeAdapter(binary=sys.executable, args=[PERM_AGENT])
        await adapter.initialize()
        new = await adapter.new_session("/tmp/wt")
        turn = await adapter.send_prompt(new.session_id, "make a file")
        updates = []
        async for update in turn.updates:
            updates.append(update)
        outcome = await turn.result
        assert outcome.stop_reason == "end_turn"
        answer = updates[0]["content"]["text"]
        assert '"outcome": "selected"' in answer
        assert '"optionId": "opt-rej"' in answer
        await adapter.dispose()

    asyncio.run(scenario())


def test_cancel_is_a_notification_without_response():
    async def scenario():
        adapter = CommandCodeAdapter(binary=sys.executable, args=[FAKE_AGENT])
        await adapter.initialize()
        new = await adapter.new_session("/tmp/wt")
        await adapter.cancel(new.session_id)
        await adapter.dispose()

    asyncio.run(scenario())
