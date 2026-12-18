import os
import subprocess
import uuid

import pytest
from typer.testing import CliRunner

from orqa.__main__ import app
from orqa.agents.plugin import (
    ComposePromptInput,
    ComposePromptResult,
    LaunchConfig,
    PromptDelivery,
    ReadySignal,
)
from orqa.daemon.lifecycle import LifecyclePoller
from orqa.proc.tmux import Tmux
from orqa.store.store import Store
from orqa.types import Channel, LifecycleState, Project

runner = CliRunner()


class FastCommandCodePlugin:
    """A stand-in for the real Command Code plugin: `sh` binary, fast
fallback."""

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
    socket = f"orqa-int-{uuid.uuid4().hex[:8]}"
    monkeypatch.setenv("ORQA_TMUX_SOCKET", socket)
    yield socket
    Tmux.with_socket(socket).kill_server()


@pytest.fixture(autouse=True)
def _fast_plugin(monkeypatch):
    import orqa.agents.session_service as session_service_mod
    import orqa.cli.agent as agent_mod
    import orqa.cli.terminal as terminal_mod

    monkeypatch.setattr(agent_mod, "resolve_plugin", lambda cli:
FastCommandCodePlugin())
    monkeypatch.setattr(terminal_mod, "resolve_plugin", lambda cli:
FastCommandCodePlugin())
    monkeypatch.setattr(session_service_mod, "resolve_plugin", lambda cli:
FastCommandCodePlugin())


@pytest.fixture
def project(tmp_path, monkeypatch):
    monkeypatch.setenv("ORQA_HOME", str(tmp_path / "data"))
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=repo,
check=True)
    subprocess.run(
        ["git", "-c", "user.email=a@b.c", "-c", "user.name=t",
            "commit", "--allow-empty", "-q", "-m", "init"],
        cwd=repo,
        check=True,
    )
    store = Store()
    store.add_project(
        Project(
            id="my-app", name="my-app", path=str(repo), prefix="ma",
            is_git=True, default_branch="main",
            created_at="2026-11-30T00:00:00.000Z", hidden=False,
        )
    )
    store.close()
    return repo

def test_phase4_flow_end_to_end(project):
    tmux = Tmux.with_socket(os.environ["ORQA_TMUX_SOCKET"])

    # 1. worktree create -> main session auto-spawned
    wt = runner.invoke(app, ["worktree", "create", "my-app", "--prompt",
"Implement auth flow"])
    assert wt.exit_code == 0
    worktree_id = wt.stdout.strip().splitlines()[-1]
    assert worktree_id == "ma-1"

    # 2. agent create -> pane live AND state working (the P4 fix)
    ag = runner.invoke(app, ["agent", "create", worktree_id, "--prompt",
"Add a README file"])
    assert ag.exit_code == 0
    agent_id = ag.stdout.strip().splitlines()[-1]
    assert agent_id.startswith("ma-1-a-")
    assert tmux.has_session(f"orqa-{agent_id}") is True

    store = Store()
    try:
        assert store.get_session(agent_id).state is LifecycleState.WORKING
    finally:
        store.close()

    # 3. poller tick on a live pane: track seeds, no transition
    poller = LifecyclePoller(Store(), tmux)
    poller.run_poll_once()
    store = Store()
    try:
        assert store.get_session(agent_id).state is LifecycleState.WORKING
    finally:
        store.close()

    # 4. send -> output shows the marker
    sent = runner.invoke(app, ["agent", "send", agent_id, "echo end-to-end-marker"])
    assert sent.exit_code == 0
    out = runner.invoke(app, ["agent", "output", agent_id])
    assert "end-to-end-marker" in out.stdout

    # 5. terminate -> pane gone, row done; poller leaves done alone
    term = runner.invoke(app, ["agent", "terminate", agent_id])
    assert term.exit_code == 0
    assert tmux.has_session(f"orqa-{agent_id}") is False
    poller.run_poll_once()
    store = Store()
    try:
        assert store.get_session(agent_id).state is LifecycleState.DONE
    finally:
        store.close()

    # 6. the death drill: 2nd agent, kill its pane, poller marks exited
    ag2 = runner.invoke(app, ["agent", "create", worktree_id, "--prompt",
"Second agent"])
    assert ag2.exit_code == 0
    agent2_id = ag2.stdout.strip().splitlines()[-1]
    tmux.kill_session(f"orqa-{agent2_id}")
    poller.run_poll_once()
    store = Store()
    try:
        assert store.get_session(agent2_id).state is LifecycleState.EXITED
    finally:
        store.close()

    # 7. main session survived everything
    store = Store()
    try:
        sessions = store.get_sessions_for_worktree(worktree_id)
        main = [s for s in sessions if s.is_main]
        assert len(main) == 1
        assert tmux.has_session(main[0].tmux_name) is True
    finally:
        store.close()

    # 8. terminal create + agent ls shows both
    term2 = runner.invoke(app, ["terminal", "create", worktree_id])
    assert term2.exit_code == 0
    terminal_id = term2.stdout.strip().splitlines()[-1]
    assert terminal_id.startswith("ma-1-t-")
    assert tmux.has_session(f"orqa-{terminal_id}") is True

    ls = runner.invoke(app, ["agent", "ls", "--worktree", worktree_id])
    assert ls.exit_code == 0
    assert agent_id in ls.stdout
    assert terminal_id in ls.stdout