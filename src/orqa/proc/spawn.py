import os
import shutil
import subprocess

from orqa.errors import CliError


class AdapterNotFoundError(CliError):
    def __init__(self , binary : str , searched_path : str ) -> None:
        super().__init__(
            f"Could not find '{binary}' on PATH. "
            f"Searched: {searched_path}. "
            f"Make sure Command Code is installed and on your PATH.",
        )
        self.binary = binary
        self.searched_path = searched_path

def capture_shell_path() -> str:
    shell = os.environ.get("SHELL" , "/bin/sh")
    try:
        result = subprocess.run(
            [shell, "-l", "-c", "printf '%s' \"$PATH\""],
            capture_output=True,
            text=True,
            timeout=5,
        )
        if result.returncode == 0 and result.stdout.strip():
            return result.stdout.strip()
    except (subprocess.TimeoutExpired, OSError):
        pass
    # Fallback: use whatever PATH the daemon already has.
    return os.environ.get("PATH", "")


def check_binary(binary : str , path : str | None = None) -> str:
    if path is None:
        path = os.environ.get("PATH", "")
    found = shutil.which(binary, path=path)
    if found is None:
        raise AdapterNotFoundError(binary, path)
    return found



