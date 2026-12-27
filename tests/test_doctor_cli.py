import json

from typer.testing import CliRunner

from orqa.__main__ import app

runner = CliRunner()


def test_doctor_cli(cli_daemon):
    result = runner.invoke(app, ["doctor"])
    assert result.exit_code == 0
    assert "git" in result.stdout
    assert "command-code" in result.stdout


def test_doctor_cli_json(cli_daemon):
    result = runner.invoke(app, ["doctor", "--json"])
    assert result.exit_code == 0
    data = json.loads(result.stdout)
    assert "checks" in data
    assert len(data["checks"]) == 4