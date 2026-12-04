import secrets
from typing import Literal


def generate_session_id(scope_id : str , kind : Literal["a" , "t"]) -> str:
    if kind not in ("a" , "t"):
        raise ValueError(f"kind must be 'a' or 't' , got {kind!r}")
    return f"{scope_id}-{kind}-{secrets.token_hex(4)}"

def tmux_name_for_session(session_id : str) -> str:
    return f"orqa-{session_id}"

