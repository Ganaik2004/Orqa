import json
import os
import subprocess
import sys
import time
import uuid
from pathlib import Path

import httpx
import pytest

from orqa.daemon.port import find_free_port

CLI = [sys.executable, "-m", "orqa"]
HEALTH_DEADLINE_S = 15


@pytest.fixture
def world(tmp_path):
    home = tmp_path / "home"
    home.mkdir()
    env = dict(os.environ)
    env["ORQA_HOME"] = str(home)
    env["ORQA_TMUX_SOCKET"] = f"orqa-auth-drill-{uuid.uuid4().hex[:8]}"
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
                if httpx.get(f"http://127.0.0.1:{port}/health",
timeout=1.0).status_code == 200:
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


def _base(daemon) -> str:
    return f"http://127.0.0.1:{daemon['port']}"


def _config(daemon) -> dict:
    path = Path(daemon["env"]["ORQA_HOME"]) / "config.json"
    return json.loads(path.read_text(encoding="utf-8"))


def _badge_headers(daemon) -> dict:
    return {"Authorization": f"Bearer {_config(daemon)['cliToken']}"}


def test_config_carries_badge_but_not_secret(daemon):
    cfg = _config(daemon)
    assert cfg["cliToken"]
    assert cfg["browserEpoch"] == 0
    assert "secret" not in cfg


def test_stranger_gets_401(daemon):
    response = httpx.get(f"{_base(daemon)}/api/projects", timeout=5)
    assert response.status_code == 401


def test_garbage_token_gets_401(daemon):
    response = httpx.get(
        f"{_base(daemon)}/api/projects",
        headers={"Authorization": "Bearer garbage"},
        timeout=5,
    )
    assert response.status_code == 401


def test_cli_token_opens_the_door(daemon):
    response = httpx.get(f"{_base(daemon)}/api/projects",
headers=_badge_headers(daemon), timeout=5)
    assert response.status_code == 200


def test_evil_origin_is_403_even_with_valid_badge(daemon):
    response = httpx.get(
        f"{_base(daemon)}/api/projects",
        headers={**_badge_headers(daemon), "Origin": "http://evil.com"},
        timeout=5,
    )
    assert response.status_code == 403


def test_full_browser_lifecycle_over_real_http(daemon):
    base = _base(daemon)
    badge = _badge_headers(daemon)

    code = httpx.post(f"{base}/api/auth/login", headers=badge,
timeout=5).json()["code"]

    response = httpx.post(f"{base}/api/auth/browser", json={"code": code},
timeout=5)
    assert response.status_code == 200
    cookie = response.cookies.get("orqa-session")
    assert cookie

    check = httpx.get(f"{base}/api/auth/check", cookies={"orqa-session":
cookie}, timeout=5)
    assert check.json() == {"ok": True, "scope": "browser"}

    sessions = httpx.get(f"{base}/api/auth/sessions", headers=badge,
timeout=5).json()
    assert len(sessions["sessions"]) == 1

    revoked = httpx.post(f"{base}/api/auth/revoke-browser", headers=badge,
timeout=5)
    assert revoked.json()["browserEpoch"] == 1

    after = httpx.get(f"{base}/api/auth/check", cookies={"orqa-session":
cookie}, timeout=5)
    assert after.status_code == 401
    assert _config(daemon)["browserEpoch"] == 1


def test_real_cli_wears_the_badge(daemon, tmp_path):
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
    result = subprocess.run(
        [*CLI, "project", "add", str(repo), "--name", "gated"],
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip().splitlines()[-1] == "gated"