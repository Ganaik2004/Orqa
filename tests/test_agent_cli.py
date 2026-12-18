import os
import uuid

import pytest
from typer.testing import CliRunner

from orqa.__main__ import app
from orqa.agents.modes import add_mode
from orqa.agents.plugin import (
    ComposePromptInput,
    ComposePromptResult,
    LaunchConfig,
    PromptDelivery,
    ReadySignal,
)
from orqa.agents.session_service import get_output, session_data_dir, terminate_session
from orqa.daemon.lifecycle import LifecycleState
from orqa.proc.tmux import Tmux
from orqa.store.store import Store
from orqa.types import Channel, Project, Session, SessionType, Worktree

runner = CliRunner()


class FastCommandCodePlugin:
    """A stand-in for the real Command Code plugin: `sh` binary, fast fallback."""

    def name(self) -> str:
        return "command-code"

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
        return ReadySignal(sentinel=None, fallback_ms=100)

    def compose_launch_prompt(self, input: ComposePromptInput) -> ComposePromptResult:
        return ComposePromptResult(
            use_shell=False,
            post_launch_input=input.task_prompt,
            post_launch_submit=True,
        )


@pytest.fixture(autouse=True)
def _isolated_tmux(monkeypatch):
    socket = f"orqa-cli-{uuid.uuid4().hex[:8]}"
    monkeypatch.setenv("ORQA_TMUX_SOCKET", socket)
    yield socket
    Tmux.with_socket(socket).kill_server()


@pytest.fixture(autouse=True)
def _fast_plugin(monkeypatch):
    import orqa.agents.session_service as session_service_mod
    import orqa.cli.agent as agent_mod
    import orqa.cli.terminal as terminal_mod

    monkeypatch.setattr(agent_mod, "resolve_plugin", lambda cli: FastCommandCodePlugin())
    monkeypatch.setattr(terminal_mod, "resolve_plugin", lambda cli: FastCommandCodePlugin())
    monkeypatch.setattr(session_service_mod, "resolve_plugin", lambda cli: FastCommandCodePlugin())


def _setup(tmp_path, monkeypatch):
    monkeypatch.setenv("ORQA_HOME", str(tmp_path / "data"))
    worktree_dir = tmp_path / "data" / "projects" / "p1" / "worktrees" / "ma-1"
    worktree_dir.mkdir(parents=True)

    store = Store()
    store.add_project(
        Project(
            id="p1", name="p1", path=str(tmp_path / "repo"), prefix="ma",
            is_git=False, default_branch="main",
            created_at="2026-11-30T00:00:00.000Z", hidden=False,
        )
    )
    store.add_worktree(
        Worktree(
            id="ma-1", project_id="p1", branch="main", branch_is_placeholder=False,
            created_at="2026-11-30T00:00:00.000Z", sort_order=1.0,
        )
    )
    store.close()
    return worktree_dir


def test_agent_create_prints_id_last(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    result = runner.invoke(
        app, ["agent", "create", "ma-1", "--prompt", "Add a README file"]
    )
    assert result.exit_code == 0
    last = result.stdout.strip().splitlines()[-1]
    assert last.startswith("ma-1-a-")

    store = Store()
    try:
        session = store.get_session(last)
        assert session is not None
        assert session.name == "add-a-readme-file"
        assert session.state is LifecycleState.WORKING
        assert Tmux.with_socket(os.environ["ORQA_TMUX_SOCKET"]).has_session(session.tmux_name) is True
    finally:
        store.close()


def test_agent_create_missing_worktree_fails(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    result = runner.invoke(app, ["agent", "create", "nope"])
    assert result.exit_code == 2


def test_agent_send_and_output(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    created = runner.invoke(app, ["agent", "create", "ma-1"])
    session_id = created.stdout.strip().splitlines()[-1]

    sent = runner.invoke(app, ["agent", "send", session_id, "echo sent-marker"])
    assert sent.exit_code == 0

    out = runner.invoke(app, ["agent", "output", session_id])
    assert "sent-marker" in out.stdout


def test_agent_terminate_blocks_main_session(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    store = Store()
    try:
        store.conn.execute(
            "INSERT INTO sessions "
            "(id, worktreeId, projectId, isMain, sortOrder, type, name, tmuxName, "
            "useTmux, channel, state, lastTransitionAt) "
            "VALUES ('ma-1-t-00112233', 'ma-1', 'p1', 1, 1.0, 'terminal', 'main', "
            "'orqa-ma-1-t-00112233', 1, 'tmux', 'not_started', '2026-11-30T00:00:00.000Z')"
        )
        store.conn.commit()
    finally:
        store.close()

    result = runner.invoke(app, ["agent", "terminate", "ma-1-t-00112233"])
    assert result.exit_code == 2


def test_terminal_create_prints_id_last(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    result = runner.invoke(app, ["terminal", "create", "ma-1"])
    assert result.exit_code == 0
    last = result.stdout.strip().splitlines()[-1]
    assert last.startswith("ma-1-t-")

    store = Store()
    try:
        session = store.get_session(last)
        assert session is not None
        assert session.name == "Terminal 1"
        assert session.mode_id is None
        assert session.state is LifecycleState.WORKING
        assert Tmux.with_socket(os.environ["ORQA_TMUX_SOCKET"]).has_session(session.tmux_name) is True
    finally:
        store.close()


def test_agent_create_prompt_file(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    prompt_file = tmp_path / "task.txt"
    prompt_file.write_text("Build the login page", encoding="utf-8")
    result = runner.invoke(
        app, ["agent", "create", "ma-1", "--prompt-file", str(prompt_file)]
    )
    assert result.exit_code == 0
    last = result.stdout.strip().splitlines()[-1]

    store = Store()
    try:
        session = store.get_session(last)
        assert session.name == "build-the-login-page"
        assert session.initial_prompt == "Build the login page"
    finally:
        store.close()


def test_agent_create_with_mode(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    mode = add_mode(name="planner", cli="command-code", context="Plan first. Write no code.")
    result = runner.invoke(
        app, ["agent", "create", "ma-1", "--mode", "planner", "--prompt", "Design auth"]
    )
    assert result.exit_code == 0
    session_id = result.stdout.strip().splitlines()[-1]

    store = Store()
    try:
        session = store.get_session(session_id)
        assert session.mode_id == mode.id
    finally:
        store.close()

    prompt_text = (session_data_dir(session_id) / "system-prompt.md").read_text(encoding="utf-8")
    assert "## Mode Instructions" in prompt_text
    assert "Plan first. Write no code." in prompt_text


def test_agent_create_unknown_mode_dies(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    result = runner.invoke(app, ["agent", "create", "ma-1", "--mode", "nope"])
    assert result.exit_code == 2
    assert "not found" in result.stderr


class NeverReadyPlugin(FastCommandCodePlugin):
    def get_ready_signal(self):
        return ReadySignal(sentinel="NEVER-SENTINEL", fallback_ms=50)


def test_agent_create_warns_when_ready_sentinel_missing(tmp_path,monkeypatch):
    _setup(tmp_path, monkeypatch)
    import orqa.cli.agent as agent_mod

    monkeypatch.setattr(agent_mod, "resolve_plugin", lambda cli:
    NeverReadyPlugin())
    result = runner.invoke(app, ["agent", "create", "ma-1"])
    assert result.exit_code == 0
    assert "did not signal ready" in result.stderr


class _SurvivorTmux:
    def kill_session(self, name):
        pass

    def has_session(self, name):
        return True


class _RecTmux:
    def __init__(self):
        self.seen = None

    def capture_pane(self, name, opts):
        self.seen = opts
        return ""


def _plain_session():
    return Session(
        id="ma-1-a-00112233", worktree_id="ma-1", project_id="p1", is_main=False,
        sort_order=1.0, type=SessionType.AGENT, name="Agent",
        tmux_name="orqa-ma-1-a-00112233", use_tmux=True, channel=Channel.TMUX,
        state=LifecycleState.WORKING,
        last_transition_at="2026-11-30T00:00:00.000Z",
    )


def test_terminate_session_reports_survivor(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    store = Store()
    try:
        session = _plain_session()
        store.add_session(session)
        survived = terminate_session(store, _SurvivorTmux(), session)
        assert survived is True
        assert store.get_session(session.id).state is LifecycleState.DONE
    finally:
        store.close()


def test_get_output_clamps_lines(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    t = _RecTmux()
    get_output(t, _plain_session(), lines=0)
    assert t.seen.lines == 1
    get_output(t, _plain_session(), lines=10**9)
    assert t.seen.lines == 10_000
