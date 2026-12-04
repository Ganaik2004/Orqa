import time
import uuid

import pytest

from orqa.proc.tmux import (
    ListErrorClass,
    NewSessionOptions,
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