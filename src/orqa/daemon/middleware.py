from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.datastructures import Headers

from orqa.daemon.origin import origin_allowed
from orqa.daemon.routes.auth import COOKIE_NAME

EXEMPT = {
    "GET": {"/health"},
        "HEAD": {"/health"},
        "POST": {"/api/auth/login", "/api/auth/browser", "/api/auth/logout"},
}

CSRF_HEADER = "x-orqa-csrf"
SAFE_METHODS = ("GET" , "HEAD" , "OPTIONS")

def _credential(request : Request) -> str | None :
    header = request.headers.get("authorization" , "")
    if header.startswith("Bearer "):
        token = header[len("Bearer "):].strip()
        if token :
            return token
    cookie = request.cookies.get(COOKIE_NAME)
    return cookie or None

def _csrf_blocked(method : str , headers : Headers) -> bool:
    authorization = headers.get("authorization", "")
    if authorization.startswith("Bearer "):
        token = authorization[len("Bearer "):].strip()
        if token:
            return False
    fetch_site = headers.get("sec-fetch-site")
    if fetch_site in ("cross-site", "same-site"):
        return True
    return method not in SAFE_METHODS and CSRF_HEADER not in headers


async def auth_middleware(request : Request , call_next):
    auth = getattr(request.app.state, "auth", None)
    if auth is None:
            return await call_next(request)
    path = request.url.path
    method = request.method
    exempt = path in EXEMPT.get(method , set())

    origin = request.headers.get("origin")
    if origin is not None and not origin_allowed(origin, request.headers.get("host")):
        if not exempt or method == "POST":
            return JSONResponse({"detail": "Forbidden."}, status_code=403)
    if exempt:
        return await call_next(request)

    token = _credential(request)
    if token is None:
        return JSONResponse({"detail": "Not authenticated."}, status_code=401)

    result = auth.verify(token)
    if _csrf_blocked(method, request.headers):
        return JSONResponse({"detail": "Missing CSRF header."}, status_code=403)
    if not result.ok:
        return JSONResponse({"detail": "Not authenticated."}, status_code=401)

    request.state.auth_payload = result.payload
    request.state.auth_token_id = token.split(".", 1)[0]
    return await call_next(request)



    


