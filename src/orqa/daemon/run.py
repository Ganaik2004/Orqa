import os
import time

import uvicorn

from orqa.agents.modes import ensure_starter_modes
from orqa.daemon.app import build_app
from orqa.daemon.auth import AuthState, TokenScope, new_secret
from orqa.daemon.config import load_config, save_config
from orqa.daemon.lifecycle import LifecycleLoop, LifecyclePoller
from orqa.daemon.lock import acquire_lock, release_lock
from orqa.daemon.port import pick_port
from orqa.daemon.recover import recover_not_started_sessions
from orqa.proc.tmux import Tmux
from orqa.store.store import Store
from orqa.timeutil import now_iso

VERSION = "0.0.1"

def _load_browser_epoch() -> int:
    raw = load_config().get("browserEpoch", 0)
    return raw if isinstance(raw, int) else 0

def run_daemon() -> None:
    lock_file = acquire_lock()

    store = Store()
    tmux = Tmux()

    recover_not_started_sessions(store , tmux)
    ensure_starter_modes()
    secret = new_secret()

    auth = AuthState(secret , _load_browser_epoch())

    port = pick_port()

    app = build_app(store = store , tmux = tmux , version = VERSION , port = port , started_at=time.monotonic()  , auth = auth)

    save_config({**load_config() , "port" : port , "pid" : os.getpid() , "startedAt" : now_iso() ,
                  "cliToken" : auth.mint(TokenScope.CLI), "browserEpoch" : auth.browser_epoch})

    loop = LifecycleLoop(LifecyclePoller(store , tmux , bus = app.state.bus))

    loop.start()

    try :
        uvicorn.run(app, host = "127.0.0.1" , port=port)
    finally:
        loop.stop()
        release_lock(lock_file)


def main() -> None:
    run_daemon()

if __name__ == "__main__":
    main()



