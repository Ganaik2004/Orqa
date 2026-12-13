import os
import socket

DEFAULT_PORT = 7421
PORT_SEARCH_RANGE = 100

class NoFreePortError(Exception):
    """No free port found in the search range."""

def port_is_free(port : int) -> bool:
    for host in ("0.0.0.0", "127.0.0.1"):
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            sock.bind((host, port))
        except OSError:
            return False
        finally:
            sock.close()
    return True

def find_free_port(start : int = DEFAULT_PORT) -> int:
    for port in range(start , start + PORT_SEARCH_RANGE):
        if port_is_free(port):
            return port
    raise NoFreePortError(f"No free port found in range {start}={start + PORT_SEARCH_RANGE - 1}")

def pick_port() -> int:
    raw = os.environ.get("ORQA_PORT")
    if raw is not None:
        try:
            port = int(raw)
        except ValueError:
            port = 0
        if port > 0:
            return port
    return find_free_port(DEFAULT_PORT)


