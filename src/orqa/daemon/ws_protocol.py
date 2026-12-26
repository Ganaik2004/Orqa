import json
from dataclasses import dataclass

from orqa.daemon.events import ServerEvent

KNOWN_CLIENT_TYPES = ("subscribe" , "unsubscribe" , "ping" ,
                      "session:open" , "session:input" ,
                      "session:resize" ,"session:close"
                      )

# Wire messages are flat: the tag plus the payload's keys. The one exception:
# the session wire dict carries its OWN "type" field ("agent"/"terminal"), so
# flattening it would overwrite the tag. Session payloads nest under their
# name instead — {"type": "session:created", "session": {...}}.
NESTED_PAYLOADS = {"session:created" : "session" ,
                    "session:updated" : "session",

                    }

MAX_TERMINAL_DIMENSION = 1000

SESSION_ERROR_REASONS = ("gone" , "transient")

@dataclass(frozen = True)
class ClientMessage:
    type : str 
    payload : dict[str , object]

def ws_message_from_event(event : ServerEvent) -> dict[str , object]:
    key = NESTED_PAYLOADS.get(event.type)
    if key is not None:
        return {"type" : event.type , key : event.payload}
    if "type" in event.payload:
        raise ValueError("event payload must not carry a 'type' key")
    return {"type" : event.type , **event.payload}

def pong_message() -> dict[str , object]:
    """The heartbeat answer the daemon sends back to a client 'ping'."""
    return {"type" : "pong"}


def _session_id(payload : dict[str , object] , msg_type : str ) -> str:
    sid = payload.get("sessionId")
    if not isinstance(sid , str) or not sid:
        raise ValueError(f"{msg_type} needs a non-empty 'sessionId'")
    return sid

def _terminal_size(payload : dict[str , object] , msg_type : str) -> None:
    """cols and rows must be real whole numbers inside 1..MAX_TERMINAL_DIMENSION."""
    for key in ("cols" , "rows"):
        value = payload.get(key)
        if not isinstance(value , int) or isinstance(value , bool) or not 1 <= value <= MAX_TERMINAL_DIMENSION:
            raise ValueError(f"{msg_type} needs '{key}' as an integer 1..{MAX_TERMINAL_DIMENSION}")


def opened_message(session_id : str) -> dict[str , object]:
    """The announcement that a hidden client finished attaching."""
    return {"type" : "session:opened" , "sessionId" : session_id}


def output_message(session_id : str , chunk : str) -> dict[str , object]:
    """One chunk of raw terminal bytes for the browser to draw."""
    return {"type" : "session:output" , "sessionId" : session_id , "chunk" : chunk}


def error_message(session_id : str , message : str , reason : str) -> dict[str , object]:
    """The honest error. reason must be 'gone' or 'transient'."""
    if reason not in SESSION_ERROR_REASONS:
        raise ValueError(f"reason must be one of {SESSION_ERROR_REASONS}")
    return {"type" : "session:error" , "sessionId" : session_id , "message" : message , "reason" : reason}


def parse_client_message(text : str) -> ClientMessage:
    """Check untrusted browser text through the four doors and return a
    ClientMessage, or raise ValueError naming the exact problem."""
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValueError("client message is not valid JSON") from exc
    if not isinstance(data , dict):
        raise ValueError("client message must be a JSON object")
    msg_type = data.get("type")
    if not isinstance(msg_type , str) or not msg_type:
        raise ValueError("client message needs a non-empty 'type'")
    if msg_type not in KNOWN_CLIENT_TYPES:
        raise ValueError(f"unknown message type: {msg_type!r}")
    payload = {key : value for key , value in data.items() if key != "type"}
    if msg_type in ("subscribe" , "unsubscribe"):
        ids = payload.get("sessionIds")
        if not isinstance(ids , list) or not all(isinstance(item , str) for item in ids):
            raise ValueError(f"{msg_type} needs 'sessionIds' as a list of strings")
    if msg_type in ("session:open" , "session:resize"):
        _session_id(payload , msg_type)
        _terminal_size(payload , msg_type)
    elif msg_type == "session:input":
        _session_id(payload , msg_type)
        if not isinstance(payload.get("data") , str):
            raise ValueError("session:input needs 'data' as a string")
    elif msg_type == "session:close":
        _session_id(payload , msg_type)
    return ClientMessage(type = msg_type , payload = payload)


