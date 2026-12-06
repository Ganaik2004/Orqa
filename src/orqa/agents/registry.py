import os
from pathlib import Path

from orqa.agents.command_code import create_command_code_plugin
from orqa.agents.plugin import AgentPlugin

SUPPORTED_CLIS = ["command-code"]

def resolve_plugin(cli : str) -> AgentPlugin:
    if cli == "command-code":
        return create_command_code_plugin()
    raise ValueError(f"Unknown CLI : {cli}")

def is_executable(path : Path) -> bool:
    return path.is_file() and os.access(path , os.X_OK)


def resolve_binary(binary : str , path : str )-> Path | None:
    if "/" in binary:
        candidates = [Path(binary)]
    else :
        candidates = [
          Path(d) / binary  for d in path.split(":") if d and d.startswith("/")
        ]

    return next(( c for c in candidates if is_executable(c)) , None)

def check_binary(binary : str) -> bool:
    return resolve_binary(binary , os.environ.get("PATH" , "")) is not None

def ensure_binary_on_path(plugin : AgentPlugin , env : dict[str , str]) -> None:
    binary = plugin.binary_name()
    path = env.get("PATH" , "")
    if resolve_binary(binary , path) is not None:
        return 
    raise ValueError(f"`{binary}` not found on PATH (searched: {path})")

