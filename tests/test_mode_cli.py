import json

from typer.testing import CliRunner

from orqa.__main__ import app
from orqa.agents.modes import add_mode, load_modes

runner = CliRunner()


def _seed(name="planner", context="Plan first, write no code."):
    return add_mode(name=name, cli="command-code", context=context)


def test_mode_ls_empty(cli_daemon):
    result = runner.invoke(app, ["mode", "ls"])
    assert result.exit_code == 0
    assert "ID" in result.stdout


def test_mode_ls_lists_modes(cli_daemon):
    _seed()
    _seed(name="reviewer", context="Review only.")
    result = runner.invoke(app, ["mode", "ls"])
    assert result.exit_code == 0
    assert "planner" in result.stdout
    assert "reviewer" in result.stdout


def test_mode_ls_json(cli_daemon):
    _seed()
    result = runner.invoke(app, ["mode", "ls", "--json"])
    assert result.exit_code == 0
    data = json.loads(result.stdout)
    # 3 starters seeded at daemon boot + planner
    assert len(data) == 4
    assert any(m["name"] == "planner" for m in data)
    assert "createdAt" in data[0]


def test_mode_add_prints_id_last(cli_daemon):
    result = runner.invoke(app, ["mode", "add", "--name", "planner",
                                 "--context", "Plan first."])
    assert result.exit_code == 0
    last = result.stdout.strip().splitlines()[-1]
    assert last.startswith("mode-")
    assert any(m.name == "planner" for m in load_modes())


def test_mode_add_context_file(tmp_path, cli_daemon):
    f = tmp_path / "ctx.txt"
    f.write_text("Review everything.", encoding="utf-8")
    result = runner.invoke(
        app, ["mode", "add", "--name", "reviewer", "--context-file", str(f)]
    )
    assert result.exit_code == 0
    reviewer = next(m for m in load_modes() if m.name == "reviewer")
    assert reviewer.context == "Review everything."


def test_mode_add_missing_context_dies(cli_daemon):
    result = runner.invoke(app, ["mode", "add", "--name", "x"])
    assert result.exit_code == 1
    assert "error:" in result.stderr


def test_mode_add_validation_error_dies(cli_daemon):
    result = runner.invoke(app, ["mode", "add", "--name", "x", "--context", "c"])
    assert result.exit_code == 0
    dup = runner.invoke(app, ["mode", "add", "--name", "x", "--context", "c"])
    assert dup.exit_code == 1
    assert "already exists" in dup.stderr


def test_mode_rm_by_name_and_id(cli_daemon):
    mode = _seed()
    r1 = runner.invoke(app, ["mode", "rm", "planner"])
    assert r1.exit_code == 0
    assert all(m.name != "planner" for m in load_modes())
    assert runner.invoke(app, ["mode", "rm", mode.id]).exit_code == 2


def test_mode_rm_unknown_dies(cli_daemon):
    result = runner.invoke(app, ["mode", "rm", "nope"])
    assert result.exit_code == 2
    assert "not found" in result.stderr


def test_mode_ls_seeds_starters(cli_daemon):
    result = runner.invoke(app, ["mode", "ls"])
    assert result.exit_code == 0
    assert "coding" in result.stdout
    assert "planning" in result.stdout
    assert "review" in result.stdout
