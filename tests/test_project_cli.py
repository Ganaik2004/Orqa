import json
import subprocess

from typer.testing import CliRunner

from orqa.__main__ import app

runner = CliRunner()


def _git_repo(tmp_path, name):
    d = tmp_path / name
    d.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(d)], check=True)
    subprocess.run(["git", "-C", str(d), "config", "user.email", "a@b.c"], check=True)
    subprocess.run(["git", "-C", str(d), "config", "user.name", "t"], check=True)
    subprocess.run(["git", "-C", str(d), "commit", "--allow-empty", "-q", "-m", "init"], check=True)
    return d


def _invoke(tmp_path, *args, stdin_input=None):
    return runner.invoke(app, list(args), input=stdin_input)


def _add(tmp_path, project_dir, *args):
    return _invoke(tmp_path, "project", "add", str(project_dir), *args)


# --- add ---


def test_add_non_git_rejected(tmp_path, cli_daemon):
    d = tmp_path / "my-app"
    d.mkdir()
    result = _add(tmp_path, d)
    assert result.exit_code != 0


def test_add_duplicate_id_exit_3(tmp_path, cli_daemon):
    a = _git_repo(tmp_path, "one")
    b = _git_repo(tmp_path, "two")
    _add(tmp_path, a, "--name", "shared")
    result = _add(tmp_path, b, "--name", "shared")
    assert result.exit_code == 3


def test_add_duplicate_path_exit_3(tmp_path, cli_daemon):
    d = _git_repo(tmp_path, "one")
    _add(tmp_path, d)
    result = _add(tmp_path, d, "--name", "two")
    assert result.exit_code == 3


def test_add_explicit_prefix(tmp_path, cli_daemon):
    d = _git_repo(tmp_path, "my-app")
    result = _add(tmp_path, d, "--prefix", "zz")
    assert result.exit_code == 0
    assert result.stdout.strip().splitlines()[-1] == "my-app"


def test_add_invalid_prefix_exit_1(tmp_path, cli_daemon):
    d = _git_repo(tmp_path, "my-app")
    result = _add(tmp_path, d, "--prefix", "INVALID")
    assert result.exit_code == 1


def test_add_duplicate_prefix_exit_3(tmp_path, cli_daemon):
    a = _git_repo(tmp_path, "one")
    b = _git_repo(tmp_path, "two")
    _add(tmp_path, a, "--prefix", "ab")
    result = _add(tmp_path, b, "--prefix", "ab")
    assert result.exit_code == 3


# --- ls ---


def test_ls_lists_projects(tmp_path, cli_daemon):
    a = _git_repo(tmp_path, "one")
    b = _git_repo(tmp_path, "two")
    _add(tmp_path, a)
    _add(tmp_path, b)
    result = _invoke(tmp_path, "project", "ls")
    assert result.exit_code == 0
    assert "one" in result.stdout
    assert "two" in result.stdout


def test_ls_json_returns_array(tmp_path, cli_daemon):
    d = _git_repo(tmp_path, "my-app")
    _add(tmp_path, d)
    result = _invoke(tmp_path, "project", "ls", "--json")
    assert result.exit_code == 0
    data = json.loads(result.stdout)
    assert isinstance(data, list)
    assert data[0]["id"] == "my-app"
    assert data[0]["name"] == "my-app"


# --- info ---


def test_info_shows_fields(tmp_path, cli_daemon):
    d = _git_repo(tmp_path, "my-app")
    _add(tmp_path, d)
    result = _invoke(tmp_path, "project", "info", "my-app")
    assert result.exit_code == 0
    assert "my-app" in result.stdout
    assert "Prefix" in result.stdout


def test_info_json_returns_object(tmp_path, cli_daemon):
    d = _git_repo(tmp_path, "my-app")
    _add(tmp_path, d)
    result = _invoke(tmp_path, "project", "info", "my-app", "--json")
    assert result.exit_code == 0
    data = json.loads(result.stdout)
    assert data["id"] == "my-app"
    assert "repoPath" in data


def test_info_unknown_exit_2(tmp_path, cli_daemon):
    result = _invoke(tmp_path, "project", "info", "nope")
    assert result.exit_code == 2


# --- rm ---


def test_rm_confirms_and_removes(tmp_path, cli_daemon):
    d = _git_repo(tmp_path, "my-app")
    _add(tmp_path, d)
    result = _invoke(tmp_path, "project", "rm", "my-app", stdin_input="my-app\n")
    assert result.exit_code == 0
    assert _invoke(tmp_path, "project", "info", "my-app").exit_code == 2


def test_rm_wrong_confirmation_exit_1(tmp_path, cli_daemon):
    d = _git_repo(tmp_path, "my-app")
    _add(tmp_path, d)
    result = _invoke(tmp_path, "project", "rm", "my-app", stdin_input="wrong\n")
    assert result.exit_code == 1
    assert _invoke(tmp_path, "project", "info", "my-app").exit_code == 0


def test_rm_unknown_exit_2(tmp_path, cli_daemon):
    result = _invoke(tmp_path, "project", "rm", "nope", stdin_input="nope\n")
    assert result.exit_code == 2
