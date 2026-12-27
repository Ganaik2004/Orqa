import fcntl
import os
import pty
import signal
import struct
import subprocess
import termios
import threading
from collections.abc import Callable

from orqa.proc.tmux import Tmux, TmuxError

READ_SIZE = 4096

class TmuxStream:
    def __init__(self , tmux_name : str , socket : str | None = None) -> None:
        self.tmux_name = tmux_name
        self.socket = socket
        self.on_chunk: Callable[[str], None] = lambda _chunk: None
        self.on_close: Callable[[], None] = lambda: None
        self.master_fd: int | None = None
        self._child: subprocess.Popen[bytes] | None = None
        self._closed = threading.Event()
        self._reader: threading.Thread | None = None

    def _prepare_session(self) -> None:
        """Hide the tmux status bar so the pane gets the full window height.

        A visible status bar eats exactly one row: resize-window -y 40 gives
        the pane 39 rows, and the shell inside reports 39. The reference
        hides it for the same reason (its attach pre-flight sets 'status off').
        """
        try:
            Tmux.with_socket(self.socket).set_option(self.tmux_name, "status", "off")
        except TmuxError:
            pass  # best effort: a missing option must not break the attach


    def attach(self , cols : int , rows : int) -> None:
        """Open a PTY, put a tmux attach-session client inside it, and start reading.

            Returns quickly; output arrives later through on_chunk. The tmux
            session itself is never touched: this is a client, not the session.
            """
        if self._closed.is_set():
            
            return
        self._prepare_session()
        master_fd, slave_fd = pty.openpty()
        self._set_pty_size(master_fd, cols, rows)

        argv = ["tmux"]
        if self.socket is not None:
            argv += ["-L", self.socket]
        # -u: force UTF-8 regardless of the locale, so box-drawing glyphs
        # arrive as real glyphs and never as '_'.
        argv += ["-u", "attach-session", "-t", self.tmux_name]

        env = {**os.environ, "TERM": "xterm-256color", "LC_ALL": "C.UTF-8"}
        self._child = subprocess.Popen(
            argv,
            stdin=slave_fd, stdout=slave_fd, stderr=slave_fd,
            close_fds=True, start_new_session=True, env=env,
        )
        os.close(slave_fd)

        self.master_fd = master_fd
        self._reader = threading.Thread(
            target=self._read_loop, name=f"tmux-read-{self.tmux_name}", daemon=True
        )
        self._reader.start()

    def _set_pty_size(self, master_fd: int, cols: int, rows: int) -> None:
        """Tell the PTY how big it is. The OS wants rows FIRST, then cols."""
        winsize = struct.pack("HHHH", rows, cols, 0, 0)
        fcntl.ioctl(master_fd, termios.TIOCSWINSZ, winsize)


    def _read_loop(self) -> None:
        """Block on the PTY until it dies; publish clean text all the way."""
        fd = self.master_fd
        if fd is None:
            return
        pending = b""
        while not self._closed.is_set():
            try:
                data = os.read(fd, READ_SIZE)
            except OSError:
                break  # EIO: the program on the other end is gone (the lab lesson)
            if not data:
                break  # a clean EOF: the client detached
            pending += data
            chunks, pending = _decode_available(pending)
            for chunk in chunks:
                self.on_chunk(chunk)
        if pending and not self._closed.is_set():
            # A trailing half-letter at the very end: keep it lossy but honest.
            self.on_chunk(pending.decode("utf-8", errors="replace"))
        if not self._closed.is_set():
            self.on_close()

    def write(self, data: str) -> None:
        """Type into the hidden client: raw bytes into the PTY master."""
        if self._closed.is_set():
            return
        fd = self.master_fd
        if fd is None:
            return  # not attached (yet) — the caller falls back to send-keys
        os.write(fd, data.encode("utf-8"))

    def is_attached(self) -> bool:
        """True once attach() has installed the PTY, false again after detach()."""
        return self.master_fd is not None

    def resize(self, cols: int, rows: int) -> None:
        """Reshape both the PTY and the tmux window to the browser's size."""
        if self._closed.is_set():
            return
        fd = self.master_fd
        if fd is not None:
            self._set_pty_size(fd, cols, rows)
        try:
            Tmux.with_socket(self.socket).resize_window(self.tmux_name, cols, rows)
        except TmuxError:
            pass  # best effort: a failed resize must never break the stream

    def detach(self) -> None:
        """Close this view only. The tmux session and the agent keep running."""
        if self._closed.is_set():
            return
        self._closed.set()

        child = self._child
        self._child = None
        if child is not None and child.poll() is None:
            try:
                # SIGHUP to the client's own process group: "your terminal
                # hung up". The tmux client detaches (Ctrl-b d), the session
                # and its panes are never touched.
                os.killpg(child.pid, signal.SIGHUP)
            except ProcessLookupError:
                pass  # already gone — nothing left to hang up

        fd, self.master_fd = self.master_fd, None
        if fd is not None:
            try:
                os.close(fd)
            except OSError:
                pass

        if child is not None:
            try:
                child.wait(timeout=0.5)
            except subprocess.TimeoutExpired:
                pass  # the reap is best effort; nothing more to do

        self.on_close()





    
def _decode_available(pending: bytes) -> tuple[list[str], bytes]:
    """Split a byte buffer into complete text chunks plus an incomplete tail.

    A read() has no idea where letters begin and end. If the tail holds half
    of a multi-byte letter, we hold those bytes back for the next call, so no
    letter is ever shredded into a replacement glyph.
    """
    chunks: list[str] = []
    while pending:
        try:
            chunks.append(pending.decode("utf-8"))
            return chunks, b""
        except UnicodeDecodeError as exc:
            prefix = pending[:exc.start].decode("utf-8")
            if exc.reason == "unexpected end of data":
                # The tail is an incomplete letter: keep it for the next read.
                if prefix:
                    chunks.append(prefix)
                return chunks, pending[exc.start:]
            # Genuinely invalid bytes: emit the valid prefix plus one
            # replacement letter, skip the bad bytes, and keep decoding.
            end = exc.end if exc.end > exc.start else exc.start + 1
            chunks.append(prefix + "\ufffd")
            pending = pending[end:]
    return chunks, b""


