import tempfile
import time
import uuid
from pathlib import Path

import pytest

from orqa.proc.tmux import (
    CapturePaneOptions,
    ListErrorClass,
    NewSessionOptions,
    SessionProbe,
    Tmux,
    TmuxError,
    classify_list_sessions_error,
    parse_list_sessions_output,
)


@pytest.fixture
def tmux():
    socket = f"orqa-test-{uuid.uuid4().hex[:8]}"
    t = Tmux.with_socket(socket)
    yield t
    t.kill_server()


def test_new_session_and_list(tmux):
    tmux.new_session(NewSessionOptions(name="one"))
    assert "one" in tmux.list_sessions()


def test_has_session_true_and_false(tmux):
    tmux.new_session(NewSessionOptions(name="one"))
    assert tmux.has_session("one") is True
    assert tmux.has_session("nope") is False


def test_kill_session_removes_it(tmux):
    tmux.new_session(NewSessionOptions(name="one"))
    tmux.kill_session("one")
    assert tmux.has_session("one") is False


def test_list_session_names_empty_when_no_server():
    t = Tmux.with_socket(f"orqa-empty-{uuid.uuid4().hex[:8]}")
    assert t.list_session_names() == set()


def test_list_sessions_empty_when_no_server():
    t = Tmux.with_socket(f"orqa-empty-{uuid.uuid4().hex[:8]}")
    assert t.list_sessions() == []


def test_parse_list_sessions_output():
    assert parse_list_sessions_output("one\n\n two \n") == {"one", "two"}


def test_classify_no_server():
    assert classify_list_sessions_error("no server running on /tmp/x") is ListErrorClass.NO_SERVER
    assert classify_list_sessions_error("error connecting to /tmp/x") is ListErrorClass.NO_SERVER


def test_classify_uninterpretable():
    assert classify_list_sessions_error("some other error") is ListErrorClass.UNINTERPRETABLE


def test_new_session_passes_cwd_and_env(tmux, tmp_path):
    tmux.new_session(
        NewSessionOptions(
            name="envtest",
            cwd=tmp_path,
            env={"FOO": "bar"},
            command=["sh", "-c", "printf '%s' \"$FOO\" > out.txt"],
        )
    )
    for _ in range(50):
        if (tmp_path / "out.txt").exists():
            break
        time.sleep(0.05)
    assert (tmp_path / "out.txt").read_text() == "bar"

def test_list_session_names_none_on_unknown_error():
    t = Tmux.with_socket("orqa-unknown-test")

    def fake_run(args):
        raise TmuxError("list-sessions", "protocol version mismatch")

    t._run = fake_run
    assert t.list_session_names() is None
    assert t.list_sessions() == []


def _wait_for(tmux, target, needle, timeout=3.0):
    out = ""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        out = tmux.capture_pane(target, CapturePaneOptions(lines=20))
        if needle in out:
            return out
        time.sleep(0.05)
    return out


def test_enter_true_runs_the_command(tmux):
    tmux.new_session(NewSessionOptions(name="cap"))
    tmux.send_keys("cap", "echo hello-$((40+2))", enter=True)
    out = _wait_for(tmux, "cap", "hello-42")
    assert "hello-42" in out, out


def test_enter_false_types_but_does_not_run(tmux):
    tmux.new_session(NewSessionOptions(name="type"))
    tmux.send_keys("type", "echo hello-$((40+2))", enter=False)
    out = _wait_for(tmux, "type", "$((40+2))")
    assert "$((40+2))" in out, out
    assert "hello-42" not in out, out

def test_paste_buffer_then_enter_runs(tmux):
    tmux.new_session(NewSessionOptions(name="pb"))
    tmux.paste_buffer("pb", "_orqa_send-test", "echo pasted-marker")
    tmux.send_keys("pb", "", enter=True)
    out = ""
    for _ in range(50):
        out = tmux.capture_pane("pb", CapturePaneOptions(lines=20))
        if "pasted-marker" in out:
            break
        time.sleep(0.05)
    assert "pasted-marker" in out


def test_paste_buffer_cleans_up_temp_file_on_failure(tmux):
    tmux.new_session(NewSessionOptions(name="pbclean"))
    buf = f"_orqa_send-{uuid.uuid4().hex[:8]}"
    with pytest.raises(TmuxError):
        tmux.paste_buffer("no-such-session", buf, "data")
    leftovers = list(Path(tempfile.gettempdir()).glob(f"orqa-buf-{buf}-*"))
    assert leftovers == []




def test_probe_session_exists(tmux):
    tmux.new_session(NewSessionOptions(name="one"))
    assert tmux.probe_session("one") is SessionProbe.EXISTS


def test_probe_session_missing(tmux):
    tmux.new_session(NewSessionOptions(name="one"))
    assert tmux.probe_session("nope") is SessionProbe.MISSING


def test_probe_session_unreachable_when_no_server():
    t = Tmux.with_socket(f"orqa-empty-{uuid.uuid4().hex[:8]}")
    assert t.probe_session("anything") is SessionProbe.UNREACHABLE