import shutil
from unittest.mock import patch

import pytest

from orqa.proc.spawn import (
    AdapterNotFoundError,
    capture_shell_path,
    check_binary,
)

# ---------- capture_shell_path ----------

def test_capture_shell_path_returns_non_empty(monkeypatch):
    # The login shell should produce a non-empty PATH.
    result = capture_shell_path()
    assert isinstance(result, str)
    assert len(result) > 0


def test_capture_shell_path_falls_back_on_timeout(monkeypatch):
    # If the shell hangs, we fall back to os.environ["PATH"].
    monkeypatch.setenv("PATH", "/fake/path")
    monkeypatch.setenv("SHELL", "/bin/sh")

    def fake_run(*args, **kwargs):
        raise __import__("subprocess").TimeoutExpired(cmd="sh",
timeout=5)

    with patch("orqa.proc.spawn.subprocess.run",
side_effect=fake_run):
        result = capture_shell_path()
    assert result == "/fake/path"


def test_capture_shell_path_falls_back_on_missing_shell(monkeypatch):
    # If SHELL is unset and /bin/sh is missing, fall back to env PATH.
    monkeypatch.delenv("SHELL", raising=False)
    monkeypatch.setenv("PATH", "/env/path")

    def fake_run(*args, **kwargs):
        raise OSError("no such file")

    with patch("orqa.proc.spawn.subprocess.run",
side_effect=fake_run):
        result = capture_shell_path()
    assert result == "/env/path"


def test_capture_shell_path_uses_shell_output(monkeypatch):
    # When the shell prints a PATH, we use it.
    monkeypatch.setenv("SHELL", "/bin/bash")

    class FakeResult:
        returncode = 0
        stdout = "/usr/local/bin:/usr/bin:/bin"

    with patch("orqa.proc.spawn.subprocess.run",
return_value=FakeResult()):
        result = capture_shell_path()
    assert result == "/usr/local/bin:/usr/bin:/bin"


def test_capture_shell_path_ignores_bad_returncode(monkeypatch):
    # A non-zero exit code means we fall back.
    monkeypatch.setenv("SHELL", "/bin/bash")
    monkeypatch.setenv("PATH", "/fallback")

    class FakeResult:
        returncode = 1
        stdout = ""

    with patch("orqa.proc.spawn.subprocess.run",
return_value=FakeResult()):
        result = capture_shell_path()
    assert result == "/fallback"


# ---------- check_binary ----------

def test_check_binary_found():
    # 'python' (or 'python3') should exist on the test PATH.
    name = "python3" if shutil.which("python3") else "python"
    found = check_binary(name)
    assert found is not None
    assert name in found


def test_check_binary_missing_raises():
    with pytest.raises(AdapterNotFoundError) as exc_info:
        check_binary("definitely-not-a-real-binary-xyz")
    assert exc_info.value.binary == "definitely-not-a-real-binary-xyz"
    assert "Could not find" in str(exc_info.value)


def test_check_binary_custom_path_found(tmp_path):
    # Create a fake executable in a temp dir and find it via custom path.
    fake_bin = tmp_path / "mytool"
    fake_bin.write_text("#!/bin/sh\necho hi\n")
    fake_bin.chmod(0o755)
    found = check_binary("mytool", path=str(tmp_path))
    assert found == str(fake_bin)


def test_check_binary_custom_path_missing():
    with pytest.raises(AdapterNotFoundError) as exc_info:
        check_binary("nope", path="/nonexistent/dir")
    assert exc_info.value.searched_path == "/nonexistent/dir"


def test_adapter_not_found_is_cli_error():
    from orqa.errors import CliError

    assert issubclass(AdapterNotFoundError, CliError)