import time

from fastapi import APIRouter, Request

router = APIRouter()

@router.get("/health")
def health(request : Request) -> dict:
    return {
        "ok" : True , 
        "version" : request.app.state.version,
        "port" : request.app.state.port,
        "uptime" : int(time.monotonic() - request.app.state.started_at),
    }