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
    SpawnOptions,
    create_session,
    derive_session_name,
    spawn_session,
)
from orqa.errors import NotFoundError
from orqa.proc.tmux import CapturePaneOptions, Tmux
from orqa.store.store import Store
from orqa.types import Channel, LifecycleState, Session, SessionNameSource, SessionType


class FakePlugin:
    """A test agent whose binary is `sh`; prints a sentinel, then sleeps."""

    def __init__(
        self,
        *,
        binary="sh",
        sentinel=">",
        fallback_ms=2000,
        command=None,
        post_launch_input="echo pasted-marker",
        post_launch_submit=True,
        extra_env=None,
    ):
        self._binary = binary
        self._sentinel = sentinel
        self._fallback_ms = fallback_ms
        self._command = command
        self._post_launch_input = post_launch_input
        self._post_launch_submit = post_launch_submit
        self._extra_env = extra_env or {}
        self.composed = []

    def name(self) -> str:
        return "fake"

    def binary_name(self) -> str:
        return self._binary

    def default_model(self) -> str:
        return ""

    def prompt_delivery(self) -> PromptDelivery:
        return PromptDelivery.POST_LAUNCH

    def default_channel(self) -> Channel:
        return Channel.TMUX

    def get_launch_command(self, cfg: LaunchConfig) -> list[str]:
        if self._command is not None:
            return self._command
        return ["sh", "-c", "echo '> '; sleep 30"]

    def get_environment(self, cfg: LaunchConfig) -> dict[str, str]:
        return dict(self._extra_env)

    def get_ready_signal(self) -> ReadySignal:
        return ReadySignal(sentinel=self._sentinel, fallback_ms=self._fallback_ms)

    def compose_launch_prompt(self, input: ComposePromptInput) -> ComposePromptResult:
        self.composed.append(input)
        return ComposePromptResult(
            use_shell=False,
            post_launch_input=self._post_launch_input,
            post_launch_submit=self._post_launch_submit,
        )


@pytest.fixture
def tmux():
    t = Tmux.with_socket(f"orqa-spawn-{uuid.uuid4().hex[:8]}")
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


# ---- derive_session_name -------------------------------------------------


def test_derive_session_name_explicit_name_wins():
    name, source = derive_session_name("My agent", SessionType.AGENT, "Add a README", 1)
    assert name == "My agent"
    assert source is SessionNameSource.USER


def test_derive_session_name_prompt_slug_for_agent():
    name, source = derive_session_name(None, SessionType.AGENT, "Add a README file", 1)
    assert name == "add-a-readme-file"
    assert source is SessionNameSource.AUTO


def test_derive_session_name_filler_prompt_falls_back():
    name, source = derive_session_name(None, SessionType.AGENT, "...", 3)
    assert name == "Agent 3"
    assert source is None


def test_derive_session_name_terminal_fallback():
    name, source = derive_session_name(None, SessionType.TERMINAL, None, 2)
    assert name == "Terminal 2"
    assert source is None


# ---- create_session ------------------------------------------------------


def test_create_session_agent_inserts_row_and_bumps_counter(store):
    plugin = FakePlugin()
    session = create_session(
        store,
        project_id="p1",
        worktree_id="ma-1",
        session_type=SessionType.AGENT,
        is_main=False,
        channel=Channel.TMUX,
        plugin=plugin,
        prompt="Add a README",
    )
    assert session.id.startswith("ma-1-a-")
    assert session.tmux_name == f"orqa-{session.id}"
    assert session.name == "add-a-readme"
    assert session.name_source is SessionNameSource.AUTO
    assert session.state is LifecycleState.NOT_STARTED
    assert session.channel is Channel.TMUX
    assert store.get_next_agent_seq("ma-1") == 1
    assert store.get_session(session.id) is not None


def test_create_session_terminal_uses_terminal_counter(store):
    session = create_session(
        store,
        project_id="p1",
        worktree_id="ma-1",
        session_type=SessionType.TERMINAL,
        is_main=False,
        channel=Channel.TMUX,
        plugin=FakePlugin(),
    )
    assert session.id.startswith("ma-1-t-")
    assert session.name == "Terminal 1"
    assert session.name_source is None
    assert store.get_next_terminal_seq("ma-1") == 1


def test_create_session_counter_is_monotonic(store):
    plugin = FakePlugin()
    first = create_session(
        store, project_id="p1", worktree_id="ma-1", session_type=SessionType.AGENT,
        is_main=False, channel=Channel.TMUX, plugin=plugin,
    )
    second = create_session(
        store, project_id="p1", worktree_id="ma-1", session_type=SessionType.AGENT,
        is_main=False, channel=Channel.TMUX, plugin=plugin,
    )
    assert first.name == "Agent 1"
    assert second.name == "Agent 2"
    assert store.get_next_agent_seq("ma-1") == 2


def test_create_session_missing_worktree_raises(store):
    with pytest.raises(NotFoundError):
        create_session(
            store, project_id="p1", worktree_id="nope", session_type=SessionType.AGENT,
            is_main=False, channel=Channel.TMUX, plugin=FakePlugin(),
        )


# ---- spawn_session -------------------------------------------------------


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


def test_spawn_session_creates_tmux_and_sees_sentinel(store, tmux):
    session = _session()
    result = spawn_session(
        SpawnOptions(
            tmux=tmux,
            session=session,
            plugin=FakePlugin(),
            cwd=Path("/tmp"),
            system_prompt="You are a test agent.",
        )
    )
    assert result.ready is True
    assert tmux.has_session(session.tmux_name) is True


def test_spawn_session_no_sentinel_sleeps_fallback(store, tmux):
    session = _session()
    plugin = FakePlugin(sentinel=None, fallback_ms=150)
    result = spawn_session(
        SpawnOptions(
            tmux=tmux,
            session=session,
            plugin=plugin,
            cwd=Path("/tmp"),
            system_prompt="You are a test agent.",
        )
    )
    assert result.ready is False
    assert tmux.has_session(session.tmux_name) is True


def test_spawn_session_missing_binary_fails_before_tmux(store, tmux):
    session = _session()
    plugin = FakePlugin(binary="definitely-not-a-real-binary-xyz")
    with pytest.raises(ValueError):
        spawn_session(
            SpawnOptions(
                tmux=tmux,
                session=session,
                plugin=plugin,
                cwd=Path("/tmp"),
                system_prompt="You are a test agent.",
            )
        )
    assert tmux.has_session(session.tmux_name) is False


def test_spawn_session_pastes_prompt_and_enters(store, tmux):
    session = _session()
    plugin = FakePlugin(sentinel=None, fallback_ms=150, command=["sh", "-c", "sleep 30"])
    spawn_session(
        SpawnOptions(
            tmux=tmux,
            session=session,
            plugin=plugin,
            cwd=Path("/tmp"),
            system_prompt="You are a test agent.",
        )
    )
    out = ""
    for _ in range(50):
        out = tmux.capture_pane(session.tmux_name, CapturePaneOptions(lines=20))
        if "pasted-marker" in out:
            break
        time.sleep(0.05)
    assert "pasted-marker" in out


def test_spawn_session_pane_gone_skips_paste(store, tmux):
    session = _session()
    plugin = FakePlugin(
        sentinel=None,
        fallback_ms=150,
        command=["sh", "-c", "true"],
        post_launch_input="echo pasted-marker",
    )
    result = spawn_session(
        SpawnOptions(
            tmux=tmux,
            session=session,
            plugin=plugin,
            cwd=Path("/tmp"),
            system_prompt="You are a test agent.",
        )
    )
    assert result.pane_gone is True
    assert result.ready is False


def test_spawn_session_writes_system_prompt_file(store, tmux, tmp_path, monkeypatch):
    monkeypatch.setenv("ORQA_HOME", str(tmp_path / "orqa-home"))

    session = _session()
    plugin = FakePlugin(sentinel=None, fallback_ms=150, command=["sh", "-c", "sleep 30"])
    spawn_session(
        SpawnOptions(
            tmux=tmux,
            session=session,
            plugin=plugin,
            cwd=Path("/tmp"),
            system_prompt="You are a test agent.",
        )
    )
    prompt_file = tmp_path / "orqa-home" / "sessions" / session.id / "system-prompt.md"
    assert prompt_file.read_text(encoding="utf-8") == "You are a test agent."