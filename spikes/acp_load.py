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


def start_and_initialize():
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
    return proc


def main():
    cwd = os.getcwd()

    # First process: create a session and send one message.
    proc = start_and_initialize()
    send(proc, {"jsonrpc": "2.0", "id": 2, "method": "session/new",
                "params": {"cwd": cwd, "mcpServers": []}})
    session_id = read_until_id(proc, 2)["result"]["sessionId"]
    print("session id:", session_id, flush=True)

    send(proc, {"jsonrpc": "2.0", "id": 3, "method":
"session/prompt",
                "params": {"sessionId": session_id,
                            "prompt": [{"type": "text", "text": "My name is Ravi. Remember it."}]}})
    read_until_id(proc, 3)

    # Kill the first process.
    proc.terminate()
    proc.wait()
    print("===== killed the adapter; starting a new one =====",
flush=True)

    # New process: load the SAME session. This replays the history.
    proc2 = start_and_initialize()
    send(proc2, {"jsonrpc": "2.0", "id": 2, "method":
"session/load",
                    "params": {"sessionId": session_id, "cwd": cwd,
"mcpServers": []}})
    read_until_id(proc2, 2)

    # Now ask a follow-up that requires remembering the earlier message.
    send(proc2, {"jsonrpc": "2.0", "id": 3, "method":
"session/prompt",
                    "params": {"sessionId": session_id,
                            "prompt": [{"type": "text", "text":
"What is my name?"}]}})
    read_until_id(proc2, 3)

    proc2.terminate()
    proc2.wait()


if __name__ == "__main__":
    main()