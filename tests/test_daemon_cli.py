import json
import os
import signal

import pytest
from typer.testing import CliRunner

from orqa.cli.daemon import app as daemon_app
from orqa.daemon.config import load_config

runner = CliRunner()


@pytest.fixture(autouse=True)
def _isolated_home(tmp_path, monkeypatch):
    monkeypatch.setenv("ORQA_HOME", str(tmp_path / "data"))


@pytest.fixture(autouse=True)
def _stop_daemon():
    yield
    pid = load_config().get("pid")
    if pid:
        try:
            os.kill(pid, signal.SIGTERM)
        except ProcessLookupError:
            pass


def test_start_status_stop_flow():
    result = runner.invoke(daemon_app, ["start"])
    assert result.exit_code == 0
    assert "Daemon started" in result.stdout

    cfg = load_config()
    assert cfg.get("port") > 0
    assert cfg.get("pid") > 0

    status = runner.invoke(daemon_app, ["status"])
    assert status.exit_code == 0
    assert "running" in status.stdout

    stop = runner.invoke(daemon_app, ["stop"])
    assert stop.exit_code == 0
    assert "stopped" in stop.stdout.lower()

    after = runner.invoke(daemon_app, ["status"])
    assert "not running" in after.stdout


def test_start_when_running_conflicts():
    assert runner.invoke(daemon_app, ["start"]).exit_code == 0
    second = runner.invoke(daemon_app, ["start"])
    assert second.exit_code == 3


def test_stop_when_not_running_exits_4():
    result = runner.invoke(daemon_app, ["stop"])
    assert result.exit_code == 4


def test_status_not_running_exits_0():
    result = runner.invoke(daemon_app, ["status"])
    assert result.exit_code == 0
    assert "not running" in result.stdout


def test_status_json_when_running():
    assert runner.invoke(daemon_app, ["start"]).exit_code == 0
    result = runner.invoke(daemon_app, ["status", "--json"])
    info = json.loads(result.stdout)
    assert info["running"] is True
    assert info["port"] > 0