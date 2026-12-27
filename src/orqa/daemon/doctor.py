import platform
import socket
import subprocess
import sys

from orqa.agents.registry import check_binary

CHECK_TIMEOUT_S = 5.0


def _run_version(cmd: list[str]) -> tuple[str, str]:
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=CHECK_TIMEOUT_S, check=False)
    except FileNotFoundError:
        return "error", f"`{cmd[0]}` not found"
    except subprocess.TimeoutExpired:
        return "timeout", f"`{cmd[0]}` did not answer within {CHECK_TIMEOUT_S}s"

    lines = (proc.stdout or proc.stderr).strip().splitlines()
    first = lines[0] if lines else ""
    if proc.returncode == 0:
        return "ok", first
    return "error", first or f"`{cmd[0]}` failed"

def run_doctor_checks() -> list[dict]:
    checks: list[dict] = []
    for name, cmd, hint in (
        ("git", ["git", "--version"], "Install git (e.g. sudo apt install git)."),
        ("tmux", ["tmux", "-V"], "Install tmux (e.g. sudo apt install tmux)."),
        ("python", [sys.executable, "--version"], None),
    ):
        status, detail = _run_version(cmd)
        checks.append({"name": name, "status": status, "detail": detail, "installHint": hint})

    ok = check_binary("command-code")
    checks.append({
        "name": "command-code",
        "status": "ok" if ok else "error",
        "detail": "found on PATH" if ok else "not found on PATH",
        "installHint": None if ok else "Install the command-code CLI and add it to your PATH.",
    })
    return checks


def doctor_report() -> dict:
    return {
        "hostname": socket.gethostname(),
        "hostOs": platform.system(),
        "checks": run_doctor_checks(),
    }