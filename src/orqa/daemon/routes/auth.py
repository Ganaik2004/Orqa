import secrets

from fastapi import APIRouter, HTTPException, Request

from orqa.daemon.auth import BROWSER_TTL_MS, AuthState, TokenScope
from orqa.timeutil import now_ms

router = APIRouter()

CODE_TTL_MS = 5 * 60 * 1000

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

    if not result.ok or result.payload["scope"] != TokenScope.CLI:
            raise HTTPException(status_code=401, detail="a valid CLI token is required")

    return {"code": request.app.state.codes.mint(), "expiresInMs": CODE_TTL_MS}


@router.post("/auth/browser")
def browser_login(request : Request , body : dict) -> dict:
    auth : AuthState | None = request.app.state.auth
    if auth is None :
        raise HTTPException(status_code=503 , detail = "authentication is not configured")
    code = body.get("code")
    if not isinstance(code, str) or not request.app.state.codes.redeem(code):
            raise HTTPException(status_code=401, detail="invalid or expired code")
    return {"token": auth.mint(TokenScope.BROWSER), "expiresInMs": BROWSER_TTL_MS}
    

