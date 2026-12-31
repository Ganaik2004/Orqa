import json
import os
import subprocess


def send(proc, msg):
    proc.stdin.write(json.dumps(msg) + "\n")
    proc.stdin.flush()


def read_line(proc):
    line = proc.stdout.readline()
    return line if line else None


def read_until_id(proc, target_id):
    while True:
        line = read_line(proc)
        if line is None:
            raise RuntimeError("cmd acp closed before responding")
        msg = json.loads(line)
        print("<<<", json.dumps(msg), flush=True)
        if msg.get("id") == target_id:
            return msg


def respond_permission(proc, msg, kind):
    option = None
    for opt in msg["params"]["options"]:
        if opt.get("kind") == kind:
            option = opt
            break
    if option is None:
        outcome = {"outcome": "cancelled"}
    else:
        outcome = {"outcome": "selected", "optionId":
option["optionId"]}
    print(">>> answering permission with:", kind, flush=True)
    send(proc, {"jsonrpc": "2.0", "id": msg["id"], "result":
{"outcome": outcome}})


def run_turn(proc, session_id, prompt_id, text, decision):
    send(proc, {
        "jsonrpc": "2.0", "id": prompt_id, "method":
"session/prompt",
        "params": {"sessionId": session_id, "prompt": [{"type":
"text", "text": text}]},
    })
    while True:
        line = read_line(proc)
        if line is None:
            raise RuntimeError("cmd acp closed mid-turn")
        msg = json.loads(line)
        print("<<<", json.dumps(msg), flush=True)
        if msg.get("method") == "session/request_permission":
            respond_permission(proc, msg, decision)
        elif msg.get("id") == prompt_id:
            return msg


def main():
    proc = subprocess.Popen(
        ["cmd", "acp"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    )

    send(proc, {"jsonrpc": "2.0", "id": 1, "method": "initialize",
                "params": {"protocolVersion": 1,
                            "clientCapabilities": {"fs":
{"readTextFile": True, "writeTextFile": True}}}})
    read_until_id(proc, 1)

    cwd = os.getcwd()
    send(proc, {"jsonrpc": "2.0", "id": 2, "method": "session/new",
                "params": {"cwd": cwd, "mcpServers": []}})
    session_id = read_until_id(proc, 2)["result"]["sessionId"]
    print("session id:", session_id, flush=True)

    # Turn 1: ask for something that needs permission, and DENY it.
    print("===== TURN 1: deny the permission =====", flush=True)
    run_turn(proc, session_id, 3,
                "Create a file named spike-test.txt with the text hello inside it.",
                "reject_once")

    # Turn 2: ask again, and this time ALLOW it.
    print("===== TURN 2: allow the permission =====", flush=True)
    run_turn(proc, session_id, 4,
                "Create a file named spike-test.txt with the text hello inside it.",
                "allow_once")

    proc.terminate()
    proc.wait()


if __name__ == "__main__":
    main()