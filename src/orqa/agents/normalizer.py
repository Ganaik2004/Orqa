import uuid

from orqa.timeutil import now_iso
from orqa.types import ChatEvent, ChatEventType


def _make_event(session_id : str , 
                seq : int , 
                event_type : ChatEventType, 
                content : dict , 
                ) -> ChatEvent:
    return ChatEvent(
        id = str(uuid.uuid4()),
        session_id=session_id,
        seq = seq,
        rev = 1,
        type = event_type , 
        content = content , 
        delivery_state = None , 
        created_at = now_iso()
    )


def normalize_update(raw : dict , session_id  : str , seq : int) -> ChatEvent | None :

    update_type = raw.get("sessionUpdate" , "")
    match update_type:
        case "agent_message_chunk":
            content = raw.get("content", {})
            text = content.get("text", "") if isinstance(content, dict) else str(content)
            return _make_event(
                session_id, seq, ChatEventType.AGENT_MESSAGE,
                {"text": text, "streaming": True},
            )

        case "agent_thought_chunk":
            content = raw.get("content", {})
            text = content.get("text", "") if isinstance(content, dict) else str(content)
            return _make_event(
                session_id, seq, ChatEventType.THINKING,
                {"text": text},
            )

        case "tool_call":
            return _make_event(
                session_id, seq, ChatEventType.TOOL_CALL,
                {
                    "toolCallId": raw.get("toolCallId", ""),
                    "title": raw.get("title", ""),
                    "kind": raw.get("kind", ""),
                    "status": raw.get("status", "pending"),
                    "input": raw.get("rawInput"),
                    "locations": raw.get("locations", []),
                },
            )

        case "tool_call_update":
            return _make_event(
                session_id, seq, ChatEventType.TOOL_CALL,
                {
                    "toolCallId": raw.get("toolCallId", ""),
                    "status": raw.get("status", ""),
                    "output": raw.get("content"),
                    "refinedInput": raw.get("rawInput"),
                },
            )

        case "plan":
            entries = raw.get("entries", [])
            summary = "; ".join(
                e.get("content", "") for e in entries if isinstance(e, dict)
            )
            return _make_event(
                session_id, seq, ChatEventType.PLAN,
                {"text": summary or "plan updated", "entries": entries},
            )

        case "current_mode_update":
            return _make_event(
                session_id, seq, ChatEventType.SYSTEM,
                {"modeId": raw.get("currentModeId", "")},
            )

        case "available_commands_update":
            commands = raw.get("availableCommands", [])
            return _make_event(
                session_id, seq, ChatEventType.SYSTEM,
                {"commands": commands},
            )

        case "usage_update":
            return _make_event(
                session_id, seq, ChatEventType.SYSTEM,
                {"usage": raw.get("usage", {})},
            )

        # Skipped updates (return None):
        case "user_message_chunk":
            return None  # daemon-owned; already synthesized

        case "session_info_update" | "config_option_update":
            return None  # not rendered

        case _:
            return None  # unknown type; skip silently