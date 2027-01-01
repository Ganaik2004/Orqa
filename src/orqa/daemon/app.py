import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from orqa.agents.command_code import CommandCodeAdapter
from orqa.daemon.auth import AuthState
from orqa.daemon.events import EventBus
from orqa.daemon.fanout import run_fanout
from orqa.daemon.middleware import auth_middleware
from orqa.daemon.routes.auth import OneTimeCodeStore
from orqa.daemon.routes.auth import router as auth_router
from orqa.daemon.routes.config import router as config_router
from orqa.daemon.routes.doctor import router as doctor_router
from orqa.daemon.routes.health import router as health_router
from orqa.daemon.routes.modes import router as modes_router
from orqa.daemon.routes.projects import router as projects_router
from orqa.daemon.routes.sessions import router as sessions_router
from orqa.daemon.routes.worktrees import router as worktrees_router
from orqa.daemon.routes.ws import router as ws_router
from orqa.daemon.ws_hub import WsHub
from orqa.store.store import Store


def build_app(store : Store, version : str , port : int , started_at : float , auth : AuthState | None = None) -> FastAPI:
    app = FastAPI(title = "orqa daemon" , lifespan=lifespan)
    app.state.store = store
    app.state.version = version
    app.state.port = port
    app.state.started_at = started_at
    app.state.auth = auth
    app.state.codes = OneTimeCodeStore()
    app.state.hub = WsHub()
    app.state.bus = EventBus()
    app.state.adapters = {}
    app.state.adapter_factory = CommandCodeAdapter
    app.state.tasks = set()
    app.include_router(health_router)
    app.include_router(projects_router , prefix="/api")
    app.include_router(worktrees_router , prefix="/api")
    app.include_router(sessions_router, prefix="/api")
    app.include_router(modes_router, prefix="/api")
    app.include_router(auth_router, prefix="/api")
    app.include_router(ws_router)
    app.include_router(doctor_router, prefix="/api")
    app.include_router(config_router, prefix="/api")
    app.middleware("http")(auth_middleware)
    return app


@asynccontextmanager
async def lifespan(app : FastAPI) -> AsyncIterator[None]:
    task = asyncio.create_task(run_fanout(app.state.bus , app.state.hub))
    try:
        yield
    finally:
        app.state.bus.close()
        await task