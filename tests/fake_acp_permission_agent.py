#!/usr/bin/env python3
"""Fake ACP agent that asks for permission during a turn.

It echoes the client's permission answer back as an agent message chunk, so a
test can prove the adapter answered with the reject_once option.
"""
import json
import sys


def send(msg):
    sys.stdout.write(json.dumps(msg) + "\n")
    sys.stdout.flush()


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        req = json.loads(line)
        method = req.get("method")
        req_id = req.get("id")

        if method == "initialize":
            send({"jsonrpc": "2.0", "id": req_id, "result": {"protocolVersion": 1, "agentCapabilities": {}}})
        elif method == "session/new":
            send({"jsonrpc": "2.0", "id": req_id, "result": {"sessionId": "perm-sess"}})
        elif method == "session/set_mode":
            send({"jsonrpc": "2.0", "id": req_id, "result": {}})
        elif method == "session/prompt":
            send({
                "jsonrpc": "2.0",
                "id": "perm-1",
                "method": "session/request_permission",
                "params": {
                    "sessionId": "perm-sess",
                    "options": [
                        {"optionId": "opt-allow", "kind": "allow_once"},
                        {"optionId": "opt-rej", "kind": "reject_once"},
                    ],
                },
            })
            for line2 in sys.stdin:
                answer = json.loads(line2)
                if answer.get("id") == "perm-1":
                    text = json.dumps(answer.get("result", {}).get("outcome", {}))
                    send({
                        "jsonrpc": "2.0",
                        "method": "session/update",
                        "params": {
                            "sessionId": "perm-sess",
                            "update": {
                                "sessionUpdate": "agent_message_chunk",
                                "content": {"type": "text", "text": text},
                            },
                        },
                    })
                    send({"jsonrpc": "2.0", "id": req_id, "result": {"stopReason": "end_turn"}})
                    break
        elif method == "session/cancel":
            pass
        else:
            send({"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": "Method not found"}})


if __name__ == "__main__":
    main()
