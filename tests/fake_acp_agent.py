#!/usr/bin/env python3
"""Fake ACP agent for integration testing.

Speaks JSON-RPC over stdio. Responds to initialize, session/new,
session/set_mode, and session/prompt (streams 3 updates + stopReason
+ 1 out-of-band update).
"""
import json
import sys


def send(msg):
    sys.stdout.write(json.dumps(msg) + "\n")
    sys.stdout.flush()


def main():
    session_id = None
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        req = json.loads(line)
        method = req.get("method")
        req_id = req.get("id")

        if method == "initialize":
            send({
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "protocolVersion": 1,
                    "agentCapabilities": {
                        "loadSession": False,
                        "promptCapabilities": {
                            "image": False,
                            "audio": False,
                            "embeddedContext": False,
                        },
                    },
                    "agentInfo": {"name": "fake-agent", "version":
"0.0.1"},
                },
            })

        elif method == "session/new":
            session_id = "fake-sess-123"
            send({
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"sessionId": session_id},
            })

        elif method == "session/set_mode":
            send({
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {},
            })

        elif method == "session/prompt":
            sid = req["params"].get("sessionId", session_id)
            # 3 in-flight updates
            send({"jsonrpc": "2.0", "method": "session/update",
"params": {
                "sessionId": sid,
                "update": {"sessionUpdate": "agent_message_chunk",
"content": {"type": "text", "text": "Hello "}},
            }})
            send({"jsonrpc": "2.0", "method": "session/update",
"params": {
                "sessionId": sid,
                "update": {"sessionUpdate": "agent_message_chunk",
"content": {"type": "text", "text": "world!"}},
            }})
            send({"jsonrpc": "2.0", "method": "session/update",
"params": {
                "sessionId": sid,
                "update": {"sessionUpdate": "tool_call",
"toolCallId": "tc-1", "title": "Read file", "kind": "read", "status":
"pending"},
            }})
            # stopReason (turn ends)
            send({
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"stopReason": "end_turn"},
            })
            # 1 out-of-band update (autonomous work after turn)
            send({"jsonrpc": "2.0", "method": "session/update",
"params": {
                "sessionId": sid,
                "update": {"sessionUpdate": "agent_message_chunk",
"content": {"type": "text", "text": "Post-turn update"}},
            }})

        elif method == "session/cancel":
            pass  # notification, no response

        else:
            send({
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32601, "message": f"Method not found: {method}"},
            })


if __name__ == "__main__":
    main()