import secrets

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse

from orqa.daemon.auth import BROWSER_TTL_MS, AuthState, TokenScope
from orqa.daemon.config import load_config, save_config
from orqa.timeutil import now_ms

router = APIRouter()

CODE_TTL_MS = 5 * 60 * 1000
COOKIE_NAME = "orqa-session"
BROWSER_MAX_AGE_S = 7 * 24 * 60 * 60

class OneTimeCodeStore:
    def __init__(self) -> None:
        self._codes : dict[str , int] = {}

    def mint(self) -> str :
        code  = secrets.token_hex(16)
        self._codes[code] = now_ms() + CODE_TTL_MS
        return code

    def redeem(self , code : str ) -> bool:
        expires_at = self._codes.pop(code , None)
        if expires_at is None:
            return False
        return now_ms() <= expires_at



def _bearer_token(request : Request) -> str  | None:
    header = request.headers.get("authorization" , "")
    if not header.startswith("Bearer "):
        return None
    token = header[len("Bearer "):].strip()
    return token or None


@router.post("/auth/login")
def login(request : Request) -> dict:
    auth : AuthState | None = request.app.state.auth
    if auth is None :
        raise HTTPException(status_code=503 , detail="authentication is not configured.")
    token = _bearer_token(request)
    if token is None:
        raise HTTPException(status_code=401, detail="a valid CLI token is required")

    result = auth.verify(token)

    if not result.ok or result.payload is None or result.payload.get("scope") != TokenScope.CLI:
            raise HTTPException(status_code=401, detail="a valid CLI token is required")

    return {"code": request.app.state.codes.mint(), "expiresInMs": CODE_TTL_MS}


@router.post("/auth/browser")
def browser_login(request : Request , body : dict) -> JSONResponse:
    auth : AuthState | None = request.app.state.auth

    if auth is None :
        raise HTTPException(status_code=503 , detail = "authentication is not configured")
    
    code = body.get("code")

    if not isinstance(code, str) or not request.app.state.codes.redeem(code):
            raise HTTPException(status_code=401, detail="invalid or expired code")

    response = JSONResponse({"ok": True, "expiresInMs": BROWSER_TTL_MS})

    response.set_cookie(
        COOKIE_NAME , 
        auth.mint(TokenScope.BROWSER),
        max_age=BROWSER_MAX_AGE_S,
        httponly=True,
        samesite="strict",
        path="/",)

    return response


def _token_from_request(request : Request) -> str | None:
    token = _bearer_token(request)
    if token is not None:
        return token
    cookie  = request.cookies.get(COOKIE_NAME)
    return cookie or None

@router.get("/auth/check")
def check(request : Request) -> dict:
    auth: AuthState | None = request.app.state.auth
    if auth is None:
        raise HTTPException(status_code=503, detail="authentication is not configured")
    token = _token_from_request(request)
    if token is None:
        raise HTTPException(status_code=401, detail="not authenticated")
    result = auth.verify(token)
    if not result.ok or result.payload is None:
        raise HTTPException(status_code=401, detail="not authenticated")
    return {"ok": True, "scope": result.payload.get("scope")}


@router.post("/auth/logout")
def logout() -> JSONResponse:
    response = JSONResponse({"ok": True})
    response.set_cookie(
        COOKIE_NAME, "", max_age=0, httponly=True, samesite="strict", path="/"
    )
    return response

@router.get("/auth/sessions")
def auth_sessions(request: Request) -> dict:
    auth: AuthState | None = request.app.state.auth
    if auth is None:
        raise HTTPException(status_code=503, detail="authentication is not configured")
    sessions = [
        {"tokenId": s.token_id, "issuedAt": s.issued_at, "expiresAt": s.expires_at}
        for s in auth.active_browser_sessions()
    ]
    return {
        "sessions": sessions,
        "currentTokenId": getattr(request.state, "auth_token_id", None),
    }


@router.post("/auth/sessions/{token_id}/revoke")
def revoke_session(token_id: str, request: Request) -> dict:
    auth: AuthState | None = request.app.state.auth
    if auth is None:
        raise HTTPException(status_code=503, detail="authentication is not configured")
    if not auth.revoke_session(token_id):
        raise HTTPException(status_code=404, detail="session not found")
    return {"ok": True}


@router.post("/auth/revoke-browser")
def revoke_browser(request: Request) -> dict:
    auth: AuthState | None = request.app.state.auth
    if auth is None:
        raise HTTPException(status_code=503, detail="authentication is not configured")
    new_epoch = auth.revoke_all()
    save_config({**load_config(), "browserEpoch": new_epoch})
    return {"ok": True, "browserEpoch": new_epoch}


