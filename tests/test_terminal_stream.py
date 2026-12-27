import time
import uuid

import pytest

from orqa.daemon.streams.terminal import TmuxStream, _decode_available
from orqa.proc.tmux import NewSessionOptions, Tmux


@pytest.fixture
def tmux():
    socket = f"orqa-stream-{uuid.uuid4().hex[:8]}"
    t = Tmux.with_socket(socket)
    yield t
    t.kill_server()


def test_decode_available_passes_clean_text_through():
    chunks, pending = _decode_available(b"hello")
    assert chunks == ["hello"]
    assert pending == b""


def test_decode_available_holds_a_split_letter():
    euro = "\u20ac".encode("utf-8")  # '€' is three bytes
    chunks, pending = _decode_available(b"abc" + euro[:2])
    assert chunks == ["abc"]
    assert pending == euro[:2]
    chunks2, pending2 = _decode_available(pending + euro[2:])
    assert chunks2 == ["\u20ac"]
    assert pending2 == b""


def test_decode_available_replaces_invalid_bytes():
    chunks, pending = _decode_available(b"a\xffb")
    assert chunks == ["a\ufffd", "b"]
    assert pending == b""


def test_attach_repaints_the_current_screen(tmux):
    tmux.new_session(NewSessionOptions(name="web"))
    chunks: list[str] = []
    stream = TmuxStream("web", socket=tmux.socket)
    stream.on_chunk = chunks.append
    stream.attach(cols=80, rows=24)
    deadline = time.monotonic() + 5.0
    while time.monotonic() < deadline and not chunks:
        time.sleep(0.05)
    assert chunks, "no output arrived after attach"


def test_command_output_streams_through_the_client(tmux):
    tmux.new_session(NewSessionOptions(name="web"))
    chunks: list[str] = []
    stream = TmuxStream("web", socket=tmux.socket)
    stream.on_chunk = chunks.append
    stream.attach(cols=80, rows=24)
    time.sleep(0.3)  # let the attach finish before we type
    tmux.send_keys("web", "echo marker-4711", enter=True)
    text = ""
    deadline = time.monotonic() + 5.0
    while time.monotonic() < deadline:
        text = "".join(chunks)
        if "marker-4711" in text:
            break
        time.sleep(0.05)
    assert "marker-4711" in text


def test_utf8_letters_survive_chunk_boundaries(tmux):
    tmux.new_session(NewSessionOptions(name="web"))
    chunks: list[str] = []
    stream = TmuxStream("web", socket=tmux.socket)
    stream.on_chunk = chunks.append
    stream.attach(cols=80, rows=24)
    time.sleep(0.3)
    # '€' is three bytes and 4096 is not divisible by three, so at least one
    # read boundary MUST land inside a letter — the exact danger we guard.
    tmux.send_keys("web", "python3 -c \"print('\u20ac' * 3000, flush=True)\"",
enter=True)
    text = ""
    deadline = time.monotonic() + 10.0
    while time.monotonic() < deadline:
        text = "".join(chunks)
        if text.count("\u20ac") >= 3000:
            break
        time.sleep(0.05)
    assert "\ufffd" not in text, "a letter was shredded at a chunk boundary"
    assert text.count("\u20ac") >= 3000


def test_close_fires_when_the_session_dies(tmux):
    tmux.new_session(NewSessionOptions(name="web"))
    closed: list[None] = []
    stream = TmuxStream("web", socket=tmux.socket)
    stream.on_close = lambda: closed.append(None)
    stream.attach(cols=80, rows=24)
    time.sleep(0.3)
    tmux.kill_session("web")
    deadline = time.monotonic() + 5.0
    while time.monotonic() < deadline and not closed:
        time.sleep(0.05)
    assert closed, "on_close never fired after the session died"



def test_write_types_into_the_client(tmux):
    tmux.new_session(NewSessionOptions(name="web"))
    chunks: list[str] = []
    stream = TmuxStream("web", socket=tmux.socket)
    stream.on_chunk = chunks.append
    stream.attach(cols=80, rows=24)
    time.sleep(0.3)
    stream.write("echo typed-by-stream\n")
    text = ""
    deadline = time.monotonic() + 5.0
    while time.monotonic() < deadline:
        text = "".join(chunks)
        if "typed-by-stream" in text:
            break
        time.sleep(0.05)
    assert "typed-by-stream" in text


def test_is_attached_lifecycle(tmux):
    tmux.new_session(NewSessionOptions(name="web"))
    stream = TmuxStream("web", socket=tmux.socket)
    assert stream.is_attached() is False
    stream.attach(cols=80, rows=24)
    assert stream.is_attached() is True
    stream.detach()
    assert stream.is_attached() is False


def test_detach_keeps_the_session_alive(tmux):
    tmux.new_session(NewSessionOptions(name="web"))
    closed: list[None] = []
    stream = TmuxStream("web", socket=tmux.socket)
    stream.on_close = lambda: closed.append(None)
    stream.attach(cols=80, rows=24)
    time.sleep(0.3)
    stream.detach()
    assert closed, "on_close did not fire"
    assert tmux.has_session("web") is True, "the kitchen must survive the closed window"


def test_detach_is_idempotent(tmux):
    tmux.new_session(NewSessionOptions(name="web"))
    closed: list[None] = []
    stream = TmuxStream("web", socket=tmux.socket)
    stream.on_close = lambda: closed.append(None)
    stream.attach(cols=80, rows=24)
    time.sleep(0.3)
    stream.detach()
    stream.detach()
    assert len(closed) == 1


def test_resize_shapes_the_window(tmux):
    tmux.new_session(NewSessionOptions(name="web"))
    chunks: list[str] = []
    stream = TmuxStream("web", socket=tmux.socket)
    stream.on_chunk = chunks.append
    stream.attach(cols=80, rows=24)
    time.sleep(0.3)
    stream.resize(120, 40)
    stream.write("stty size\n")
    text = ""
    deadline = time.monotonic() + 5.0
    while time.monotonic() < deadline:
        text = "".join(chunks)
        if "40 120" in text:
            break
        time.sleep(0.05)
    assert "40 120" in text