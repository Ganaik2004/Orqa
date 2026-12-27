import os
import subprocess
import tempfile
from dataclasses import dataclass, field
from enum import Enum, StrEnum, auto
from pathlib import Path


@dataclass
class CapturePaneOptions:
    escape : bool = False
    lines : int | None = None


class TmuxError(Exception):
    def __init__(self, args : str , stderr : str) -> None:
        super().__init__(f"tmux {args}: {stderr}")
        self.args_text = args
        self.stderr = stderr

class ListErrorClass(Enum):
    NO_SERVER = auto()
    UNINTERPRETABLE = auto()


def parse_list_sessions_output(stdout : str) -> set[str]:
    return {line.strip() for line in stdout.splitlines() if line.strip()}

def classify_list_sessions_error(stderr: str) -> ListErrorClass:
    text = stderr.lower()
    if (
        "no server running" in text
        or "error connecting to" in text
        or "no such file or directory" in text
    ):
        return ListErrorClass.NO_SERVER
    return ListErrorClass.UNINTERPRETABLE

@dataclass
class NewSessionOptions:
    name : str
    cwd : Path | None = None
    env : dict[str , str] = field(default_factory=dict)
    command : list[str] | None = None

class SessionProbe(StrEnum):
    EXISTS = "exists"
    MISSING = "missing"
    UNREACHABLE = "unreachable"


class Tmux:
    def __init__(self , socket : str | None = None) -> None:
        self.socket = socket

    @classmethod
    def new(cls) -> "Tmux":
        return cls()

    @classmethod
    def with_socket(cls , socket : str) -> "Tmux":
        return cls(socket)

    def _run(self,args : list[str]) -> str:
        argv = ["tmux"]
        if self.socket is not None:
            argv += ["-L" , self.socket]
        argv += args

        try: 
            result = subprocess.run(argv , capture_output = True , text = True)
        except OSError as e:
            raise TmuxError(" ".join(args), f"io: {e}") from e

        if result.returncode != 0:
            raise TmuxError(" ".join(args) , result.stderr.strip())
        return result.stdout.strip()

    def has_session(self,name: str) -> bool:
        try:
            self._run(["has-session" , "-t" , name])
            return True
        except TmuxError:
            return False
    def probe_session(self, name: str) -> SessionProbe:
        """Three answers to "is the session there?": exists, missing, unreachable.

        A plain bool would collapse "the session does not exist" together
        with "tmux could not be reached at all". Those must never be
        reported the same way: the first is terminal (the browser shows the
        exited banner), the second is a hiccup (the browser keeps waiting).
        """
        try:
            self._run(["has-session", "-t", name])
            return SessionProbe.EXISTS
        except TmuxError as exc:
            text = exc.stderr.lower()
            if any(
                phrase in text
                for phrase in ("can't find session", "cant find session", "session not found", "no such session")
            ):
                return SessionProbe.MISSING
            return SessionProbe.UNREACHABLE
        
    def kill_session(self, name: str) -> None:
        try:
            self._run(["kill-session" , "-t" , name])
        except TmuxError:
            pass

    def kill_server(self) -> None:
        try:
            self._run(["kill-server"])
        except TmuxError:
            pass

    def new_session(self,opts: NewSessionOptions)-> None:
        args = ["new-session" , "-d" , "-s" , opts.name]
        if opts.cwd is not None:
            args += ["-c" , str(opts.cwd)]
        for key, value in opts.env.items():
            args += ["-e", f"{key}={value}"]
        if opts.command:
            args += opts.command
        self._run(args)

    def send_keys(self,target : str , keys : str , enter : bool) -> None:
        args = ["send-keys" , "-t" , target , keys]
        if enter :
            args.append("Enter")
        self._run(args)

    def send_keys_literal(self, target: str, data: str) -> None:
        """Type raw text, character for character (no key-name interpretation)."""
        self._run(["send-keys", "-t", target, "-l", data])

    def capture_pane(self , target : str , opts : CapturePaneOptions) -> str:
        args = ["capture-pane" , "-p" , "-t" , target]
        if opts.escape:
            args.append("-e")
        if opts.lines is not None:
            args += ["-S" , f"-{opts.lines}"]
        return self._run(args)
    
    def paste_buffer(self, target: str, buffer_id: str, data: str) -> None:
        tmp = tempfile.NamedTemporaryFile(
            "w", prefix=f"orqa-buf-{buffer_id}-", delete=False, encoding="utf-8"
        )
        tmp_path = tmp.name
        try:
            with tmp:
                tmp.write(data)
            self._run(["load-buffer", "-b", buffer_id, tmp_path])
            try:
                self._run(["paste-buffer", "-b", buffer_id, "-d", "-p", "-t", target])
            except TmuxError:
                try:
                    self._run(["delete-buffer", "-b", buffer_id])
                except TmuxError:
                    pass
                raise
        finally:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass

    def list_sessions(self) -> list[str]:
        names = self.list_session_names()
        if names is None:
            return []
        return sorted(names)

    def list_session_names(self) -> set[str] | None:
        try:
            stdout = self._run(["list-sessions", "-F", "#{session_name}"])
        except TmuxError as e:
            if classify_list_sessions_error(e.stderr) is ListErrorClass.NO_SERVER:
                return set()
            return None
        return parse_list_sessions_output(stdout)

    def attach_session(self , name : str) -> None:
            """Attach the user's terminal to a running session (no capture — the user takes over)."""
            argv = ["tmux"]
            if self.socket is not None:
                argv += ["-L" , self.socket]
            argv += ["attach-session" , "-t" , name]
            subprocess.run(argv)

    def resize_window(self, name: str, cols: int, rows: int) -> None:
        args = ["resize-window", "-t", name, "-x", str(cols), "-y", str(rows)]
        self._run(args)

    def set_option(self, target: str, name: str, value: str) -> None:
        self._run(["set-option", "-t", target, name, value])

   

    
            



