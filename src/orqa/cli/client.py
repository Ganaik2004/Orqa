import os

import httpx

from orqa.cli.output import die
from orqa.daemon.config import load_config
from orqa.errors import ExitCode

DAEMON_TIMEOUT_S = 5.0
DAEMON_DOWN_MESSAGE = "Daemon is not running . Run 'orqa daemon start' first."

_STATUS_TO_EXIT = {
    404 : ExitCode.NOT_FOUND,
    409 : ExitCode.CONFLICT,
    401 : ExitCode.UNAUTHORIZED
}


def daemon_url() -> str | None:
    raw = os.environ.get("ORQA_DAEMON_URL")
    if raw and raw.strip():
        return raw.rstrip("/")
    port = load_config().get("port")
    if not port:
        return None
    return f"http://127.0.0.1:{port}"


def daemon_url_or_die() -> str:
    url = daemon_url()
    if url is None:
        die(DAEMON_DOWN_MESSAGE, int(ExitCode.DAEMON_DOWN))
    return url

def request(method : str , path : str , **kwargs) -> httpx.Response:
    client = httpx.Client(base_url=daemon_url_or_die() , timeout=DAEMON_TIMEOUT_S)
    try :
        response = client.request(method , f"/api{path}" , **kwargs)
    except httpx.ConnectError:
        die(DAEMON_DOWN_MESSAGE , int(ExitCode.DAEMON_DOWN))
    except httpx.TimeoutException:
        die(
                f"The daemon did not respond within {DAEMON_TIMEOUT_S} seconds.",
                int(ExitCode.FAILURE),
            )

    if response.status_code >= 400:
        detail = "The daemon answered with an error."
        try :
            detail = response.json().get("detail" , detail)
        except ValueError:
            pass
        code = _STATUS_TO_EXIT.get(response.status_code, ExitCode.FAILURE)
        die(detail , int(code))

    return response

def get(path: str, **params) -> httpx.Response:
    return request("GET", path, params=params)


def post(path: str, body: dict | None = None) -> httpx.Response:
    return request("POST", path, json=body)


def delete(path: str) -> httpx.Response:
    return request("DELETE", path)
