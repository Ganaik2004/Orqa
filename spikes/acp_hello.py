import json
import os
import subprocess


def send(proc , msg):
    proc.stdin.write(json.dumps(msg) + "\n")
    proc.stdin.flush()

def read_line(proc):
    """Read one line (one JSON object) from the agent's stdout."""
    line = proc.stdout.readline()
    return line if line else None

def read_until_id(proc , target_id):
    while True:
        line = read_line(proc)
        if line is None:
            raise RuntimeError("Cmd acp closed before responding.")
        
        msg = json.loads(line)
        print("<<<" , json.dumps(msg), flush=True)
        if msg.get("id") == target_id:
            return msg

def main():
    proc = subprocess.Popen(
        ["cmdc" , "acp"] , 
        stdin = subprocess.PIPE,
        stdout = subprocess.PIPE,
        text = True,
    )
    send(proc, {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": 1,
                "clientCapabilities": {"fs": {"readTextFile": True, "writeTextFile": True}},
            },
        })

    read_until_id(proc, 1)

    cwd = os.getcwd()
    send(proc, {
        "jsonrpc": "2.0",
        "id": 2,
        "method": "session/new",
        "params": {"cwd": cwd, "mcpServers": []},
    })

    new_session = read_until_id(proc, 2)
    session_id = new_session["result"]["sessionId"]
    print("session id:", session_id, flush=True)

    # 4. session/prompt -- send one message.
    send(proc, {
        "jsonrpc": "2.0",
        "id": 3,
        "method": "session/prompt",
        "params": {
            "sessionId": session_id,
            "prompt": [{"type": "text", "text": "Reply with exactly one word: hello"}],
        },
    })

    # 5. Print every update until the prompt response (id 3) arrives.
    read_until_id(proc, 3)

    proc.terminate()
    proc.wait()



if __name__ == "__main__":
    main()

    





