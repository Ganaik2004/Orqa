from typer.testing import CliRunner

from orqa import __version__
from orqa.__main__ import app


def test_version_flag_prints_version_and_exits_zero():
    result = CliRunner().invoke(app, ["--version"])
    assert result.exit_code == 0
    assert result.output.strip() == __version__
