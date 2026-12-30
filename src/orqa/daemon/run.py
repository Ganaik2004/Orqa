import os
import time

import uvicorn

from orqa.agents.modes import ensure_starter_modes
from orqa.daemon.app import build_app
from orqa.daemon.auth import AuthState, TokenScope, new_secret
from orqa.daemon.config import load_config, save_config
from orqa.daemon.lock import acquire_lock, release_lock
from orqa.daemon.port import pick_port
from orqa.store.store import Store
from orqa.timeutil import now_iso

VERSION = "0.0.1"

def _load_browser_epoch() -> int:
    raw = load_config().get("browserEpoch", 0)
    return raw if isinstance(raw, int) else 0

def run_daemon() -> None:
    lock_file = acquire_lock()

    store = Store()

    ensure_starter_modes()
    secret = new_secret()

    auth = AuthState(secret , _load_browser_epoch())

    port = pick_port()

    app = build_app(store = store , version = VERSION , port = port , started_at=time.monotonic()  , auth = auth)

    save_config({**load_config() , "port" : port , "pid" : os.getpid() , "startedAt" : now_iso() ,
                  "cliToken" : auth.mint(TokenScope.CLI), "browserEpoch" : auth.browser_epoch})

    try :
        uvicorn.run(app, host = "127.0.0.1" , port=port)
    finally:
        release_lock(lock_file)


def main() -> None:
    run_daemon()

if __name__ == "__main__":
    main()



