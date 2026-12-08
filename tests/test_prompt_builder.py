from orqa.agents.prompt_builder import SKILL_ASSET, build_prompt, load_skill_md
from orqa.types import Channel, LifecycleState, Project, Session, SessionType, Worktree


def _project():
    return Project(
        id="my-app", name="my-app", path="/tmp/my-app", prefix="ma",
        is_git=True, default_branch="main",
        created_at="2026-11-30T00:00:00.000Z", hidden=False,
    )


def _worktree(**overrides):
    base = dict(
        id="ma-1", project_id="my-app", branch="feature/auth",
        branch_is_placeholder=False, base_branch="main", base_sha="abc123",
        created_at="2026-11-30T00:00:00.000Z", sort_order=1.0,
    )
    base.update(overrides)
    return Worktree(**base)


def _session(sid, **overrides):
    base = dict(
        id=sid, worktree_id="ma-1", project_id="my-app", is_main=False,
        sort_order=1.0, type=SessionType.AGENT, name="Agent",
        tmux_name=f"orqa-{sid}", use_tmux=True, channel=Channel.TMUX,
        state=LifecycleState.WORKING,
        last_transition_at="2026-11-30T00:00:00.000Z",
    )
    base.update(overrides)
    return Session(**base)


def test_load_skill_md_reads_the_asset():
    assert SKILL_ASSET.is_file()
    text = load_skill_md()
    assert "orqa" in text
    assert len(text) > 50


def test_build_prompt_base_and_context():
    prompt = build_prompt(
        project=_project(), worktree=_worktree(),
        mode_context=None, user_prompt="Add a README",
    )
    sp = prompt.system_prompt
    assert "You are an AI coding agent" in sp
    assert "## Context" in sp
    assert "feature/auth" in sp
    assert "abc123" in sp
    assert "worktrees/ma-1" in sp
    assert prompt.task_prompt == "Add a README"


def test_build_prompt_mode_instructions():
    prompt = build_prompt(
        project=_project(), worktree=_worktree(),
        mode_context="Plan first. Write no code.", user_prompt=None,
    )
    assert "## Mode Instructions" in prompt.system_prompt
    assert "Plan first. Write no code." in prompt.system_prompt


def test_build_prompt_no_mode_no_section():
    prompt = build_prompt(
        project=_project(), worktree=_worktree(),
        mode_context=None, user_prompt=None,
    )
    assert "## Mode Instructions" not in prompt.system_prompt


def test_build_prompt_empty_task_is_none():
    prompt = build_prompt(
        project=_project(), worktree=_worktree(),
        mode_context=None, user_prompt="",
    )
    assert prompt.task_prompt is None


def test_build_prompt_sibling_sessions():
    prompt = build_prompt(
        project=_project(), worktree=_worktree(),
        mode_context=None, user_prompt=None,
        sibling_sessions=[_session("ma-1-t-00112233", is_main=True,
type=SessionType.TERMINAL)],
    )
    assert "Sibling sessions" in prompt.system_prompt
    assert "ma-1-t-00112233" in prompt.system_prompt


def test_build_prompt_missing_base_sha():
    prompt = build_prompt(
        project=_project(), worktree=_worktree(base_sha=None),
        mode_context=None, user_prompt=None,
    )
    assert "@ abc123" not in prompt.system_prompt
    assert "Base branch: main" in prompt.system_prompt