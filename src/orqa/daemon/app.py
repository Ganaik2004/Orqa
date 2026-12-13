from fastapi import FastAPI

from orqa.daemon.routes.health import router as health_router


def build_app(version : str , port : int , started_at : float) -> FastAPI:
    app = FastAPI(title = "orqa daemon")
    app.state.version = version
    app.state.port = port
    app.state.started_at = started_at
    app.include_router(health_router)
    return app
