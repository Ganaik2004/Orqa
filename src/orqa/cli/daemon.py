import os
import signal
import subprocess
import sys
import time

import httpx
import typer

from orqa.cli.output import die, print_json, success
from orqa.daemon.config import load_config
from orqa.errors import ExitCode
from orqa.store.store import data_home

app = typer.Typer(name = "daemon" , help = "Run and manage the orqa daemon.")

READY_TIMEOUT_S = 10.0
STOP_TIMEOUT_S = 5.0

def daemon_log_path():
    return data_home() / "daemon.log"

def _health_ok(port : int) -> bool:
    try:
        response = httpx.get(f"http://127.0.0.1:{port}/health", timeout=1.0)
        return response.status_code == 200
    except httpx.HTTPError:
        return False


@app.command("start")
def start() -> None:
    cfg = load_config()
    if cfg.get("port") and _health_ok(cfg["port"]):
        die(f"Daemon is already running on port {cfg['port']}." , int(ExitCode.CONFLICT))

    log_path = daemon_log_path()
    log_path.parent.mkdir(parents=True , exist_ok = True)

    log_file = open(log_path , "ab")

    subprocess.Popen(
        [sys.executable, "-m", "orqa.daemon.run"],
        stdout=log_file,
        stderr=log_file,
        start_new_session=True,
        close_fds=True,
    )

    deadline = time.monotonic() + READY_TIMEOUT_S
    while time.monotonic() < deadline : 
        cfg = load_config()
        port = cfg.get("port")
        if port and _health_ok(port):
            success(f"Daemon started (pid {cfg.get('pid')}): http://127.0.0.1:{port}")
            print(f"Log: {log_path}")
            return
        time.sleep(0.1)

    die(
            f"The daemon did not become ready in time. Check the log: {log_path}",
            int(ExitCode.FAILURE),
        )


@app.command("stop")
def stop() -> None:
    cfg = load_config()
    port = cfg.get("port")
    pid = cfg.get("pid")
    if not port or not pid or not _health_ok(port):
        die("Daemon is not running.", int(ExitCode.DAEMON_DOWN))

    if not isinstance(pid, int) or not isinstance(port, int):
        die("Daemon is not running.", int(ExitCode.DAEMON_DOWN))
    os.kill(pid, signal.SIGTERM)

    deadline = time.monotonic() + STOP_TIMEOUT_S
    while time.monotonic() < deadline:
        if not _health_ok(port):
            success("Daemon stopped.")
            return
        time.sleep(0.1)

    die("The daemon did not stop in time.", int(ExitCode.FAILURE))


@app.command("status")
def status(json: bool = typer.Option(False, "--json", help="Emit a single JSON value."), ) -> None:
    cfg = load_config()
    port = cfg.get("port")
    alive = isinstance(port, int) and _health_ok(port)
    info = {
        "running": alive,
        "pid": cfg.get("pid"),
        "port": port,
        "startedAt": cfg.get("startedAt"),
        "log": str(daemon_log_path()),
    }
    if json:
        print_json(info)
        return
    print(f"Daemon: {'running' if alive else 'not running'}")
    if cfg.get("pid") is not None:
        print(f"  pid:       {cfg['pid']}")
    if port:
        print(f"  url:       http://127.0.0.1:{port}")
    if cfg.get("startedAt"):
        print(f"  startedAt: {cfg['startedAt']}")
    print(f"  log:       {daemon_log_path()}")
