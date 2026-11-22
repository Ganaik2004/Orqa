from typer.testing import CliRunner

from orqa.__main__ import app

runner = CliRunner()


def _add(tmp_path, monkeypatch, project_dir, *args):
    monkeypatch.setenv("ORQA_HOME", str(tmp_path))
    return runner.invoke(app, ["project", "add", str(project_dir), *args])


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