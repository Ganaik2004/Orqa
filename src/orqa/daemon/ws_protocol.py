import json
from dataclasses import dataclass

from orqa.daemon.events import ServerEvent

KNOWN_CLIENT_TYPES = ("subscribe" , "unsubscribe" , "ping")

# Wire messages are flat: the tag plus the payload's keys. The one exception:
# the session wire dict carries its OWN "type" field ("agent"/"terminal"), so
# flattening it would overwrite the tag. Session payloads nest under their
# name instead — {"type": "session:created", "session": {...}}.
NESTED_PAYLOADS = {"session:created" : "session" , "session:updated" : "session"}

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
    return ClientMessage(type = msg_type , payload = payload)


