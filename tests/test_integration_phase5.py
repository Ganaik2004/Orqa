"""P5.14 integration drill: a REAL daemon process + the REAL CLI over real HTTP.

No monkeypatching, no TestClient. The daemon runs as a subprocess on a free
port; the CLI talks to it through config.json, exactly like production. A fake
`command-code` binary (cat) keeps the drill hermetic — no real agent CLI needed.
"""

import os
import subprocess
import sys
import time
import uuid

import httpx
import pytest

from orqa.daemon.port import find_free_port
from orqa.proc.tmux import Tmux

CLI = [sys.executable, "-m", "orqa"]
HEALTH_DEADLINE_S = 15


@pytest.fixture
def world(tmp_path):
    """A fake command-code binary, an isolated ORQA_HOME and tmux socket."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    fake = bin_dir / "command-code"
    fake.write_text("#!/bin/sh\ncat\n", encoding="utf-8")
    fake.chmod(0o755)

    home = tmp_path / "home"
    home.mkdir()

    socket = f"orqa-drill-{uuid.uuid4().hex[:8]}"

    env = dict(os.environ)
    env["PATH"] = f"{bin_dir}{os.pathsep}{env.get('PATH', '')}"
    env["ORQA_HOME"] = str(home)
    env["ORQA_TMUX_SOCKET"] = socket
    return env


@pytest.fixture
def daemon(world):
    port = find_free_port()
    world["ORQA_PORT"] = str(port)
    proc = subprocess.Popen(
        [sys.executable, "-m", "orqa.daemon.run"],
        env=world,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        start_new_session=True,
    )
    try:
        deadline = time.monotonic() + HEALTH_DEADLINE_S
        while time.monotonic() < deadline:
            try:
                if httpx.get(f"http://127.0.0.1:{port}/health", timeout=1.0).status_code == 200:
                    break
            except httpx.HTTPError:
                pass
            time.sleep(0.1)
        else:
            log = proc.stdout.read().decode(errors="replace") if proc.stdout else ""
            pytest.fail(f"daemon did not become ready. log:\n{log}")
        yield {"port": port, "proc": proc, "env": world}
    finally:
        try:
            proc.terminate()
            proc.wait(timeout=10)
        except ProcessLookupError:
            pass
        except subprocess.TimeoutExpired:
            proc.kill()
        Tmux.with_socket(world["ORQA_TMUX_SOCKET"]).kill_server()


def _run(env, *args, timeout=60):
    return subprocess.run(
        [*CLI, *args], env=env, capture_output=True, text=True, timeout=timeout
    )


def test_full_flow_through_real_daemon(daemon, tmp_path):
    env = daemon["env"]

    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=repo, check=True)
    subprocess.run(
        ["git", "-c", "user.email=a@b.c", "-c", "user.name=t",
         "commit", "--allow-empty", "-q", "-m", "init"],
        cwd=repo,
        check=True,
    )

    # 1. project add over HTTP
    r = _run(env, "project", "add", str(repo), "--name", "shop")
    assert r.returncode == 0, r.stderr
    assert r.stdout.strip().splitlines()[-1] == "shop"

    # 2. worktree create -> daemon spawns the main session
    r = _run(env, "worktree", "create", "shop", "--prompt", "Implement auth")
    assert r.returncode == 0, r.stderr
    worktree_id = r.stdout.strip().splitlines()[-1]
    assert worktree_id == "shop-1"

    # 3. agent create -> real spawn through the daemon (15 s ready fallback)
    r = _run(env, "agent", "create", worktree_id, "--prompt", "Add README", timeout=90)
    assert r.returncode == 0, r.stderr
    agent_id = r.stdout.strip().splitlines()[-1]
    assert agent_id.startswith("shop-1-a-")

    # 4. send -> output round trip through the daemon
    r = _run(env, "agent", "send", agent_id, "echo drill-marker")
    assert r.returncode == 0, r.stderr
    r = _run(env, "agent", "output", agent_id)
    assert "drill-marker" in r.stdout

    # 5. status sees the agent
    r = _run(env, "status")
    assert r.returncode == 0, r.stderr
    assert agent_id in r.stdout

    # 6. worktree done releases the sessions
    r = _run(env, "worktree", "done", worktree_id)
    assert r.returncode == 0, r.stderr
    assert "1 agent session(s) done, 1 terminal(s) released" in r.stdout

    # 7. stop the daemon -> every command now fails with exit 4
    proc = daemon["proc"]
    proc.terminate()
    proc.wait(timeout=10)
    r = _run(env, "project", "ls")
    assert r.returncode == 4
    assert "Daemon is not running" in r.stderr
