import platform
import socket
import subprocess
import sys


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
        ("python", [sys.executable, "--version"], None),
    ):
        status, detail = _run_version(cmd)
        checks.append({"name": name, "status": status, "detail": detail, "installHint": hint})
        
    return checks


def doctor_report() -> dict:
    return {
        "hostname": socket.gethostname(),
        "hostOs": platform.system(),
        "checks": run_doctor_checks(),
    }