import os

from orqa.proc.tmux import Tmux
from orqa.store.store import Store
from orqa.types import Session, Worktree

from .output import die


def default_tmux() -> Tmux:
    """The tmux connection every CLI command uses.

    ORQA_TMUX_SOCKET isolates tests; production uses the default socket.
    """
    socket = os.environ.get("ORQA_TMUX_SOCKET")
    if socket:
        return Tmux.with_socket(socket)
    return Tmux()


def session_or_die(store: Store, session_id: str) -> Session:
    session = store.get_session(session_id)
    if session is None:
        die(f"Session '{session_id}' not found.", 2)
    return session


def worktree_or_die(store: Store, worktree_id: str) -> Worktree:
    worktree = store.get_worktree(worktree_id)
    if worktree is None:
        die(f"Worktree '{worktree_id}' not found.", 2)
    return worktree


def open_store() -> Store:
    """The single construction door for the store: bad ORQA_HOME = one clean red line."""
    try:
        return Store()
    except OSError as e:
        die(f"Cannot create the orqa data directory: {e}", 1)