import json

from typer.testing import CliRunner

from orqa.__main__ import app

runner = CliRunner()


def _invoke(tmp_path, monkeypatch, *args, stdin_input=None):
    monkeypatch.setenv("ORQA_HOME", str(tmp_path))
    return runner.invoke(app, list(args), input=stdin_input)


def _add(tmp_path, monkeypatch, project_dir, *args):
    return _invoke(tmp_path, monkeypatch, "project", "add", str(project_dir), *args)


# --- add ---


def test_add_non_git_accepted(tmp_path, monkeypatch):
    d = tmp_path / "my-app"
    d.mkdir()
    result = _add(tmp_path, monkeypatch, d)
    assert result.exit_code == 0
    assert result.stdout.strip().splitlines()[-1] == "my-app"


def test_add_duplicate_id_exit_3(tmp_path, monkeypatch):
    a = tmp_path / "one"
    b = tmp_path / "two"
    a.mkdir()
    b.mkdir()
    _add(tmp_path, monkeypatch, a, "--name", "shared")
    result = _add(tmp_path, monkeypatch, b, "--name", "shared")
    assert result.exit_code == 3


def test_add_duplicate_path_exit_3(tmp_path, monkeypatch):
    d = tmp_path / "one"
    d.mkdir()
    _add(tmp_path, monkeypatch, d)
    result = _add(tmp_path, monkeypatch, d, "--name", "two")
    assert result.exit_code == 3


def test_add_explicit_prefix(tmp_path, monkeypatch):
    d = tmp_path / "my-app"
    d.mkdir()
    result = _add(tmp_path, monkeypatch, d, "--prefix", "zz")
    assert result.exit_code == 0
    assert result.stdout.strip().splitlines()[-1] == "my-app"


def test_add_invalid_prefix_exit_1(tmp_path, monkeypatch):
    d = tmp_path / "my-app"
    d.mkdir()
    result = _add(tmp_path, monkeypatch, d, "--prefix", "INVALID")
    assert result.exit_code == 1


def test_add_duplicate_prefix_exit_3(tmp_path, monkeypatch):
    a = tmp_path / "one"
    b = tmp_path / "two"
    a.mkdir()
    b.mkdir()
    _add(tmp_path, monkeypatch, a, "--prefix", "ab")
    result = _add(tmp_path, monkeypatch, b, "--prefix", "ab")
    assert result.exit_code == 3


# --- ls ---


def test_ls_lists_projects(tmp_path, monkeypatch):
    a = tmp_path / "one"
    b = tmp_path / "two"
    a.mkdir()
    b.mkdir()
    _add(tmp_path, monkeypatch, a)
    _add(tmp_path, monkeypatch, b)
    result = _invoke(tmp_path, monkeypatch, "project", "ls")
    assert result.exit_code == 0
    assert "one" in result.stdout
    assert "two" in result.stdout


def test_ls_json_returns_array(tmp_path, monkeypatch):
    d = tmp_path / "my-app"
    d.mkdir()
    _add(tmp_path, monkeypatch, d)
    result = _invoke(tmp_path, monkeypatch, "project", "ls", "--json")
    assert result.exit_code == 0
    data = json.loads(result.stdout)
    assert isinstance(data, list)
    assert data[0]["id"] == "my-app"
    assert data[0]["name"] == "my-app"


# --- info ---


def test_info_shows_fields(tmp_path, monkeypatch):
    d = tmp_path / "my-app"
    d.mkdir()
    _add(tmp_path, monkeypatch, d)
    result = _invoke(tmp_path, monkeypatch, "project", "info", "my-app")
    assert result.exit_code == 0
    assert "my-app" in result.stdout
    assert "Prefix" in result.stdout


def test_info_json_returns_object(tmp_path, monkeypatch):
    d = tmp_path / "my-app"
    d.mkdir()
    _add(tmp_path, monkeypatch, d)
    result = _invoke(tmp_path, monkeypatch, "project", "info", "my-app", "--json")
    assert result.exit_code == 0
    data = json.loads(result.stdout)
    assert data["id"] == "my-app"
    assert data["isGit"] is False
    assert "defaultBranch" not in data


def test_info_unknown_exit_2(tmp_path, monkeypatch):
    result = _invoke(tmp_path, monkeypatch, "project", "info", "nope")
    assert result.exit_code == 2


# --- rm ---


def test_rm_confirms_and_removes(tmp_path, monkeypatch):
    d = tmp_path / "my-app"
    d.mkdir()
    _add(tmp_path, monkeypatch, d)
    result = _invoke(tmp_path, monkeypatch, "project", "rm", "my-app", stdin_input="my-app\n")
    assert result.exit_code == 0
    assert _invoke(tmp_path, monkeypatch, "project", "info", "my-app").exit_code == 2


def test_rm_wrong_confirmation_exit_1(tmp_path, monkeypatch):
    d = tmp_path / "my-app"
    d.mkdir()
    _add(tmp_path, monkeypatch, d)
    result = _invoke(tmp_path, monkeypatch, "project", "rm", "my-app", stdin_input="wrong\n")
    assert result.exit_code == 1
    assert _invoke(tmp_path, monkeypatch, "project", "info", "my-app").exit_code == 0


def test_rm_unknown_exit_2(tmp_path, monkeypatch):
    result = _invoke(tmp_path, monkeypatch, "project", "rm", "nope", stdin_input="nope\n")
    assert result.exit_code == 2
