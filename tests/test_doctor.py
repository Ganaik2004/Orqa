import subprocess

from orqa.daemon.doctor import run_doctor_checks


def _ok_run(cmd, **kwargs):
    return subprocess.CompletedProcess(args=cmd, returncode=0, stdout=f"{cmd[0]} version 1.0\n", stderr="")


def test_doctor_checks_all_ok(monkeypatch):
    monkeypatch.setattr("orqa.daemon.doctor.subprocess.run", _ok_run)
    monkeypatch.setattr("orqa.daemon.doctor.check_binary", lambda _name: True)

    checks = run_doctor_checks()

    assert [c["name"] for c in checks] == ["git", "tmux", "python", "command-code"]
    assert all(c["status"] == "ok" for c in checks)


def test_doctor_missing_tool_is_error(monkeypatch):
    def _missing(cmd, **kwargs):
        raise FileNotFoundError

    monkeypatch.setattr("orqa.daemon.doctor.subprocess.run", _missing)
    monkeypatch.setattr("orqa.daemon.doctor.check_binary", lambda _name: False)

    checks = run_doctor_checks()
    assert checks[0]["status"] == "error"
    assert checks[0]["installHint"] is not None


def test_doctor_timeout(monkeypatch):
    def _timeout(cmd, **kwargs):
        raise subprocess.TimeoutExpired(cmd, 5)

    monkeypatch.setattr("orqa.daemon.doctor.subprocess.run", _timeout)
    monkeypatch.setattr("orqa.daemon.doctor.check_binary", lambda _name: False)

    checks = run_doctor_checks()
    assert checks[0]["status"] == "timeout"