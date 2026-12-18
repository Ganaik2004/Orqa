import os
import time
from dataclasses import dataclass, field
from pathlib import Path

from orqa.agents.context import build_orqa_env
from orqa.agents.modes import resolve_mode
from orqa.agents.plugin import AgentPlugin, ComposePromptInput, LaunchConfig
from orqa.agents.prompt_builder import build_prompt
from orqa.agents.registry import ensure_binary_on_path, resolve_plugin
from orqa.errors import CliError, NotFoundError
from orqa.git_utils.slugify import slugify
from orqa.git_utils.worktree_service import worktree_path
from orqa.proc.tmux import CapturePaneOptions, NewSessionOptions, Tmux, TmuxError
from orqa.session_id import generate_session_id, tmux_name_for_session
from orqa.store.store import Store, data_home
from orqa.timeutil import now_iso, now_ms
from orqa.types import Channel, LifecycleState, Session, SessionNameSource, SessionType

READY_POLL_MS = 200


def derive_session_name(
        provided : str | None,
        session_type : SessionType, 
        prompt : str | None,
        fallback_seq : int ,
) -> tuple[str , SessionNameSource | None]:
    if provided:
        return provided, SessionNameSource.USER
    if session_type is SessionType.AGENT and prompt:
        slug = _prompt_slug(prompt)
        if slug is not None:
            return slug , SessionNameSource.AUTO

    if session_type is SessionType.TERMINAL:
        return f"Terminal {fallback_seq}" , None

    return f"Agent {fallback_seq}" , None

def _prompt_slug(prompt : str) -> str | None:
    slug = slugify(prompt)
    if slug in ("" , "project"):
        return None
    return slug

def _next_seq_and_advance(store: Store, worktree_id: str, session_type: SessionType) -> int:
    """Read the worktree's agent/terminal counter, bump it, store it back (monotonic)."""
    if session_type is SessionType.TERMINAL:
        seq = store.get_next_terminal_seq(worktree_id) + 1
        store.set_next_terminal_seq(worktree_id, seq)
        return seq
    seq = store.get_next_agent_seq(worktree_id) + 1
    store.set_next_agent_seq(worktree_id, seq)
    return seq

def create_session(
    store: Store,
    *,
    project_id: str,
    worktree_id: str,
    session_type: SessionType,
    is_main: bool,
    channel: Channel,
    plugin: AgentPlugin,
    prompt: str | None = None,
    name: str | None = None,
    mode_id: str | None = None,
    model: str | None = None,
) -> Session:
    fallback_seq = _next_seq_and_advance(store , worktree_id , session_type)
    display , name_source = derive_session_name(name , session_type , prompt , fallback_seq)

    kind = "a" if session_type is SessionType.AGENT  else "t"
    session_id = generate_session_id(worktree_id , kind)
    channel = plugin.default_channel() if channel is None else channel

    session = Session(
        id=session_id,
        worktree_id=worktree_id,
        project_id=project_id,
        is_main=is_main,
        sort_order=float(now_ms()),
        type=session_type,
        mode_id=mode_id,
        name=display,
        name_source=name_source,
        tmux_name=tmux_name_for_session(session_id),
        use_tmux=True,
        channel=channel,
        state=LifecycleState.NOT_STARTED,
        last_transition_at=now_iso(),
        model_override=model,
        initial_prompt=prompt,
    )

    store.add_session(session)
    return session

def session_data_dir(session_id : str) -> Path:
    return data_home() / "sessions" / session_id

def _system_prompt_file(session_id : str) -> Path:
    return session_data_dir(session_id) / "system-prompt.md"

@dataclass 
class SpawnOptions:
    session: Session
    plugin : AgentPlugin
    cwd : Path
    system_prompt : str 
    task_prompt : str | None = None
    model : str | None = None 
    tmux : Tmux = field(default_factory = Tmux)

@dataclass
class SpawnResult:
    ready:bool = False
    pane_gone : bool = False


def spawn_session(opts : SpawnOptions) -> SpawnResult:

    session = opts.session
    plugin = opts.plugin
    tmux = opts.tmux
    launch_cfg = LaunchConfig(model = opts.model)

    prompt_file = _system_prompt_file(session.id)
    prompt_file.parent.mkdir(parents=True , exist_ok=True)
    prompt_file.write_text(opts.system_prompt, encoding = "utf-8")

    composed = plugin.compose_launch_prompt(
        ComposePromptInput(
            system_prompt=opts.system_prompt,
            task_prompt=opts.task_prompt,
            session_id = session.id,
            system_prompt_file = str(prompt_file),
            launch_cfg = launch_cfg,
        )
    )

    env = dict(os.environ)
    env.update(build_orqa_env(project_id=session.project_id , worktree_id=session.worktree_id , session=session))
    env.update(plugin.get_environment(launch_cfg))

    ensure_binary_on_path(plugin , env)

    command_parts = plugin.get_launch_command(launch_cfg)
    if composed.launch_args:
        command_parts = command_parts + composed.launch_args

    tmux.new_session(
        NewSessionOptions(
            name=session.tmux_name,
            cwd=opts.cwd,
            env=env,
            command=command_parts,
        )
    )

    ready = plugin.get_ready_signal()

    ready_seen = _wait_ready(tmux, session.tmux_name, ready.sentinel, ready.fallback_ms)

    if composed.post_launch_input is not None:
        if not tmux.has_session(session.tmux_name):
            return SpawnResult(ready=ready_seen, pane_gone=True)
        tmux.paste_buffer(session.tmux_name, f"orqa-prompt-{session.id}", composed.post_launch_input)
        if composed.post_launch_submit:
            tmux.send_keys(session.tmux_name, "", True)

    return SpawnResult(ready=ready_seen)

def _wait_ready(tmux: Tmux, tmux_name: str, sentinel: str | None, timeout_ms: int) -> bool:
    """Poll the pane for the sentinel every 200 ms (ports wait_for_sentinel in sessions.rs).

    Returns True when the sentinel appeared, False on timeout. A pane that
    disappears ends the wait early. With no sentinel we simply sleep fallback_ms.
    """
    if sentinel is None:
        time.sleep(timeout_ms / 1000)
        return False
    deadline = time.monotonic() + timeout_ms / 1000
    while time.monotonic() < deadline:
        if not tmux.has_session(tmux_name):
            return False
        try:
            output = tmux.capture_pane(tmux_name, CapturePaneOptions(lines=50))
        except TmuxError:
            output = ""
        if sentinel in output:
            return True
        time.sleep(READY_POLL_MS / 1000)
    return False



MAX_OUTPUT_LINES = 10_000


def send_message(tmux: Tmux, session: Session, data: str, *, send_enter: bool = True) -> None:
    """Deliver one message to a running session (ports POST /sessions/:id/send).

    Paste-then-submit: the paste lands as bracketed-paste bytes, so the Enter
    is a SEPARATE send-keys — never a "\n" baked into the data.
    """
    if not tmux.has_session(session.tmux_name):
        raise ValueError(f"Session '{session.id}' is not running.")
    tmux.paste_buffer(session.tmux_name, f"orqa-send-{session.id}", data)
    if send_enter:
        tmux.send_keys(session.tmux_name, "", True)


def send_and_wait(
    tmux: Tmux,
    session: Session,
    plugin: AgentPlugin,
    data: str,
    *,
    timeout_ms: int = 60_000,
) -> bool:
    """`agent send --wait`: deliver the message, then poll until the agent is ready again.

    Returns True when the ready sentinel (re)appeared before the timeout.
    Agents without a sentinel can't signal readiness, so we sleep only the
    plugin's fallback and honestly return False.
    """
    send_message(tmux, session, data)
    ready = plugin.get_ready_signal()
    if ready.sentinel is None:
        time.sleep(min(ready.fallback_ms, timeout_ms) / 1000)
        return False
    return _wait_ready(tmux, session.tmux_name, ready.sentinel, timeout_ms)


def get_output(tmux: Tmux, session: Session, lines: int = 100) -> str:
    """Read the pane's recent output (ports GET /sessions/:id/output).

    Default 100 lines, clamped to 1..10_000. A dead pane reads as "".
    """
    n = max(1, min(lines, MAX_OUTPUT_LINES))
    try:
        return tmux.capture_pane(session.tmux_name, CapturePaneOptions(lines=n))
    except TmuxError:
        return ""


def terminate_session(store: Store, tmux: Tmux, session: Session) -> bool:
    """Kill the tmux pane and mark the row done (ports session terminate)."""
    tmux.kill_session(session.tmux_name)
    survived = tmux.has_session(session.tmux_name)
    store.update_session_state(session.id, LifecycleState.DONE, None, now_iso())
    return survived




def create_main_session(store: Store, *, project_id: str, worktree_id: str, name: str) -> Session:
        """Auto-spawned by `worktree create` — the isMain terminal session.

        The main session consumes NO agent/terminal counter (its slot is derived
        from isMain, never stored) and has no prompt: it is a plain shell in the
        worktree. It gets id kind "t" like every terminal session.
        """
        session_id = generate_session_id(worktree_id, "t")
        session = Session(
            id=session_id,
            worktree_id=worktree_id,
            project_id=project_id,
            is_main=True,
            sort_order=float(now_ms()),
            type=SessionType.TERMINAL,
            name=name,
            name_source=None,
            tmux_name=tmux_name_for_session(session_id),
            use_tmux=True,
            channel=Channel.TMUX,
            state=LifecycleState.NOT_STARTED,
            last_transition_at=now_iso(),
        )
        store.add_session(session)
        return session


def spawn_terminal(tmux: Tmux, session: Session, cwd: Path) -> None:
        """Start a plain terminal session: the default shell, no agent, no ready signal.

        command=None means tmux starts the user's shell — exactly like the
        original spawn_terminal (best-effort; callers decide what a failure means).
        """
        tmux.new_session(
            NewSessionOptions(
                name=session.tmux_name,
                cwd=cwd,
                env=dict(os.environ),
            )
        )


def list_sessions(store: Store, project_id: str | None) -> list[Session]:
    if project_id is not None:
        return store.get_sessions_for_project(project_id)
    sessions: list[Session] = []
    for project in store.get_all_projects():
        sessions.extend(store.get_sessions_for_project(project.id))
    return sessions














def spawn_agent_session(
        store : Store ,
        tmux : Tmux , 
        * ,
        worktree_id : str ,
        prompt : str | None,
        name : str | None , 
        channel : Channel , 
        model : str | None , 
        mode : str | None = None, 
) -> tuple[Session , bool , bool]:
    worktree = store.get_worktree(worktree_id)
    if worktree is None:
        raise NotFoundError(f"Worktree '{worktree_id}' not found.")
    project = store.get_project(worktree.project_id)
    if project is None:
        raise NotFoundError(f"Project '{worktree.project_id}' not found.")

    mode_obj = None
    if mode is not None:
        mode_obj = resolve_mode(mode)
        if mode_obj is None:
            raise NotFoundError(f"Mode '{mode}' not found.")

    siblings = store.get_sessions_for_worktree(worktree_id)
    built = build_prompt(
        project=project,
        worktree=worktree,
        mode_context=mode_obj.context if mode_obj else None,
        user_prompt=prompt,
        sibling_sessions=siblings,
    )

    plugin = resolve_plugin("command-code")
    session = create_session(
        store,
        project_id=project.id,
        worktree_id=worktree_id,
        session_type=SessionType.AGENT,
        is_main=False,
        channel=channel,
        plugin=plugin,
        prompt=prompt,
        name=name,
        mode_id=mode_obj.id if mode_obj else None,
        model=model,
    )

    try :
        result = spawn_session(
             SpawnOptions(
                    tmux=tmux,
                    session=session,
                    plugin=plugin,
                    cwd=worktree_path(project.id, worktree_id),
                    system_prompt=built.system_prompt,
                    task_prompt=built.task_prompt,
                    model=model,
                )
        )
    except ValueError as e:
        raise CliError(str(e)) from e 
    store.update_session_state(session.id , LifecycleState.WORKING,
  None, now_iso())
    return session , result.ready , plugin.get_ready_signal().sentinel is not None



def spawn_plain_terminal(
        store: Store, tmux: Tmux, *, worktree_id: str, name: str | None
    ) -> Session:
        worktree = store.get_worktree(worktree_id)
        if worktree is None:
            raise NotFoundError(f"Worktree '{worktree_id}' not found.")
        project = store.get_project(worktree.project_id)
        if project is None:
            raise NotFoundError(f"Project '{worktree.project_id}' not  found.")
        plugin = resolve_plugin("command-code")
        session = create_session(
            store,
            project_id=project.id,
            worktree_id=worktree_id,
            session_type=SessionType.TERMINAL,
            is_main=False,
            channel=Channel.TMUX,
            plugin=plugin,
            name=name,
        )
        spawn_terminal(tmux, session, worktree_path(project.id,
  worktree_id))
        store.update_session_state(session.id, LifecycleState.WORKING,
  None, now_iso())
        return session



