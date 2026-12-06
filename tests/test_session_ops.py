import subprocess
import time
import uuid
from pathlib import Path

import pytest

from orqa.agents.plugin import (
    ComposePromptInput,
    ComposePromptResult,
    LaunchConfig,
    PromptDelivery,
    ReadySignal,
)
from orqa.agents.session_service import (
    get_output,
    send_and_wait,
    send_message,
    terminate_session,
)
from orqa.proc.tmux import CapturePaneOptions, NewSessionOptions, Tmux
from orqa.store.store import Store
from orqa.types import Channel, LifecycleState, Session, SessionType


class FakePlugin:
    def __init__(self, *, sentinel=">", fallback_ms=2000):
        self._sentinel = sentinel
        self._fallback_ms = fallback_ms

    def name(self) -> str:
        return "fake"

    def binary_name(self) -> str:
        return "sh"

    def default_model(self) -> str:
        return ""

    def prompt_delivery(self) -> PromptDelivery:
        return PromptDelivery.POST_LAUNCH

    def default_channel(self) -> Channel:
        return Channel.TMUX

    def get_launch_command(self, cfg: LaunchConfig) -> list[str]:
        return ["sh", "-c", "sleep 30"]

    def get_environment(self, cfg: LaunchConfig) -> dict[str, str]:
        return {}

    def get_ready_signal(self) -> ReadySignal:
        return ReadySignal(sentinel=self._sentinel, fallback_ms=self._fallback_ms)

    def compose_launch_prompt(self, input: ComposePromptInput) -> ComposePromptResult:
        return ComposePromptResult(use_shell=False)


@pytest.fixture
def tmux():
    t = Tmux.with_socket(f"orqa-ops-{uuid.uuid4().hex[:8]}")
    yield t
    t.kill_server()


@pytest.fixture
def store(tmp_path):
    s = Store(db_path=tmp_path / "t.db")
    s.conn.execute(
        "INSERT INTO projects "
        "(id, absolutePath, prefix, isGit, defaultBranch, createdAt, hidden, directSessionSeq, nextWorktreeNum) "
        "VALUES (?, ?, ?, ?, ?, ?, 0, 0, 1)",
        ("p1", "/tmp/x", "px", 1, "main", "2024-01-01T00:00:00.000Z"),
    )
    s.conn.execute(
        "INSERT INTO worktrees "
        "(id, projectId, name, branch, baseBranch, baseSha, createdAt, pinnedAt, hiddenAt, sortOrder, terminalSeq, agentSeq, branchIsPlaceholder) "
        "VALUES (?, ?, NULL, 'main', 'main', 'abc', '2024-01-01T00:00:00.000Z', NULL, NULL, 1.0, 0, 0, 0)",
        ("ma-1", "p1"),
    )
    s.conn.commit()
    yield s
    s.close()


def _session(sid="ma-1-a-00112233", **overrides):
    base = dict(
        id=sid,
        worktree_id="ma-1",
        project_id="p1",
        is_main=False,
        sort_order=1.0,
        type=SessionType.AGENT,
        name="Agent 1",
        tmux_name=f"orqa-{sid}",
        use_tmux=True,
        channel=Channel.TMUX,
        state=LifecycleState.NOT_STARTED,
        last_transition_at="2024-01-01T00:00:00.000Z",
    )
    base.update(overrides)
    return Session(**base)


def _start_shell(tmux, session, command="sleep 30"):
    tmux.new_session(
        NewSessionOptions(
            name=session.tmux_name,
            cwd=Path("/tmp"),
            env={},
            command=["sh", "-c", command],
        )
    )


# ---- send_message --------------------------------------------------------


def test_send_message_pastes_and_enters(tmux, store):
    session = _session()
    _start_shell(tmux, session)
    send_message(tmux, session, "echo sent-marker")
    out = ""
    for _ in range(50):
        out = tmux.capture_pane(session.tmux_name, CapturePaneOptions(lines=20))
        if "sent-marker" in out:
            break
        time.sleep(0.05)
    assert "sent-marker" in out


def test_send_message_dead_session_raises(tmux, store):
    session = _session()
    with pytest.raises(ValueError):
        send_message(tmux, session, "echo nope")


# ---- get_output ----------------------------------------------------------


def test_get_output_returns_pane_text(tmux, store):
    session = _session()
    _start_shell(tmux, session, "echo hello-output; sleep 30")
    time.sleep(0.3)
    assert "hello-output" in get_output(tmux, session)


def test_get_output_dead_session_is_empty(tmux, store):
    session = _session()
    assert get_output(tmux, session) == ""


def test_get_output_clamps_extreme_line_values(tmux, store):
    session = _session()
    _start_shell(tmux, session, "echo clamp-marker; sleep 30")
    time.sleep(0.3)
    assert "clamp-marker" in get_output(tmux, session, lines=0)
    assert "clamp-marker" in get_output(tmux, session, lines=10_001)


# ---- terminate_session ---------------------------------------------------


def test_terminate_session_kills_and_marks_done(tmux, store):
    session = _session()
    store.add_session(session)
    _start_shell(tmux, session)
    terminate_session(store, tmux, session)
    assert tmux.has_session(session.tmux_name) is False
    got = store.get_session(session.id)
    assert got is not None
    assert got.state is LifecycleState.DONE


# ---- attach_session ------------------------------------------------------


def test_attach_session_runs_attach_with_socket(tmux, monkeypatch):
    captured = {}

    def fake_run(argv, **kwargs):
        captured["argv"] = argv
        captured["kwargs"] = kwargs

    monkeypatch.setattr(subprocess, "run", fake_run)
    tmux.attach_session("orqa-ma-1-a-00112233")
    assert captured["argv"] == [
        "tmux",
        "-L",
        tmux.socket,
        "attach-session",
        "-t",
        "orqa-ma-1-a-00112233",
    ]
    assert "capture_output" not in captured["kwargs"]


# ---- send_and_wait -------------------------------------------------------


def test_send_and_wait_returns_when_ready(tmux, store):
    session = _session()
    _start_shell(tmux, session, "sleep 0.5; echo '> '; sleep 30")
    plugin = FakePlugin(sentinel=">")
    ready = send_and_wait(tmux, session, plugin, "echo sent-marker", timeout_ms=5000)
    assert ready is True
    out = tmux.capture_pane(session.tmux_name, CapturePaneOptions(lines=20))
    assert "sent-marker" in out


def test_send_and_wait_times_out(tmux, store):
    session = _session()
    _start_shell(tmux, session, "sleep 30")
    plugin = FakePlugin(sentinel=">")
    ready = send_and_wait(tmux, session, plugin, "echo sent-marker", timeout_ms=300)
    assert ready is False


def test_send_and_wait_no_sentinel_falls_back(tmux, store):
    session = _session()
    _start_shell(tmux, session, "sleep 30")
    plugin = FakePlugin(sentinel=None, fallback_ms=100)
    ready = send_and_wait(tmux, session, plugin, "echo sent-marker", timeout_ms=5000)
    assert ready is False
