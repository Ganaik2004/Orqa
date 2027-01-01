from orqa.agents.normalizer import normalize_update
from orqa.types import ChatEventType


def test_agent_message_chunk():
    raw = {"sessionUpdate": "agent_message_chunk", "content":
{"type": "text", "text": "Hello"}}
    event = normalize_update(raw, "sess-1", 1)
    assert event is not None
    assert event.type == ChatEventType.AGENT_MESSAGE
    assert event.content["text"] == "Hello"
    assert event.seq == 1
    assert event.session_id == "sess-1"


def test_agent_thought_chunk():
    raw = {"sessionUpdate": "agent_thought_chunk", "content":
{"type": "text", "text": "Thinking..."}}
    event = normalize_update(raw, "sess-1", 2)
    assert event is not None
    assert event.type == ChatEventType.THINKING
    assert event.content["text"] == "Thinking..."


def test_tool_call():
    raw = {
        "sessionUpdate": "tool_call",
        "toolCallId": "tc-1",
        "title": "Read file",
        "kind": "read",
        "status": "pending",
        "rawInput": {"path": "/tmp/file.py"},
        "locations": [{"path": "/tmp/file.py", "line": 10}],
    }
    event = normalize_update(raw, "sess-1", 3)
    assert event is not None
    assert event.type == ChatEventType.TOOL_CALL
    assert event.content["toolCallId"] == "tc-1"
    assert event.content["title"] == "Read file"
    assert event.content["kind"] == "read"


def test_tool_call_update():
    raw = {
        "sessionUpdate": "tool_call_update",
        "toolCallId": "tc-1",
        "status": "completed",
        "content": [{"type": "text", "text": "file contents"}],
    }
    event = normalize_update(raw, "sess-1", 4)
    assert event is not None
    assert event.type == ChatEventType.TOOL_CALL
    assert event.content["status"] == "completed"


def test_plan():
    raw = {
        "sessionUpdate": "plan",
        "entries": [{"content": "Step 1"}, {"content": "Step 2"}],
    }
    event = normalize_update(raw, "sess-1", 5)
    assert event is not None
    assert event.type == ChatEventType.PLAN
    assert "Step 1" in event.content["text"]
    assert "Step 2" in event.content["text"]


def test_current_mode_update():
    raw = {"sessionUpdate": "current_mode_update", "currentModeId":
"default"}
    event = normalize_update(raw, "sess-1", 6)
    assert event is not None
    assert event.type == ChatEventType.SYSTEM
    assert event.content["modeId"] == "default"


def test_usage_update():
    raw = {"sessionUpdate": "usage_update", "usage": {"totalTokens":
100}}
    event = normalize_update(raw, "sess-1", 7)
    assert event is not None
    assert event.type == ChatEventType.SYSTEM
    assert event.content["usage"]["totalTokens"] == 100


def test_user_message_chunk_skipped():
    raw = {"sessionUpdate": "user_message_chunk", "content":
{"type": "text", "text": "Hi"}}
    event = normalize_update(raw, "sess-1", 8)
    assert event is None


def test_session_info_update_skipped():
    raw = {"sessionUpdate": "session_info_update", "title": "My Session"}
    event = normalize_update(raw, "sess-1", 9)
    assert event is None


def test_config_option_update_skipped():
    raw = {"sessionUpdate": "config_option_update", "configId":
"model"}
    event = normalize_update(raw, "sess-1", 10)
    assert event is None


def test_unknown_type_skipped():
    raw = {"sessionUpdate": "some_future_type", "data": "whatever"}
    event = normalize_update(raw, "sess-1", 11)
    assert event is None


def test_empty_update_skipped():
    raw = {}
    event = normalize_update(raw, "sess-1", 12)
    assert event is None


def test_rev_defaults_to_one():
    raw = {"sessionUpdate": "agent_message_chunk", "content":
{"type": "text", "text": "Hi"}}
    event = normalize_update(raw, "sess-1", 1)
    assert event.rev == 1


def test_id_is_unique():
    raw = {"sessionUpdate": "agent_message_chunk", "content": {"type": "text", "text": "Hi"}}
    e1 = normalize_update(raw, "sess-1", 1)
    e2 = normalize_update(raw, "sess-1", 2)
    assert e1.id != e2.id