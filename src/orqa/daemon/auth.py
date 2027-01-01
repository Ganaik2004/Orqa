import base64
import hashlib
import hmac
import json
import secrets
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

from orqa.timeutil import now_ms

BROWSER_TTL_MS = 7 * 24 * 60 * 60 * 1000

class TokenScope(StrEnum):
    CLI = "cli"
    BROWSER = "browser"

class VerifyReason(StrEnum):
    MALFORMED = "malformed"
    INVALID_SIGNATURE = "invalid_signature"
    EXPIRED = "expired"
    EPOCH_MISMATCH = "epoch_mismatch"
    REVOKED = "revoked"

@dataclass
class VerifyResult:
    ok : bool
    payload : dict[str , Any] | None = None
    reason : VerifyReason | None = None

@dataclass
class BrowserSession:
    token_id : str 
    issued_at : int
    expires_at : int



def new_secret() -> str :
    return secrets.token_hex(32)

def _sign(payload_b64 : str , secret : str ) -> str :
    return hmac.new(secret.encode() , payload_b64.encode() , hashlib.sha256).hexdigest()

def _mint_payload(payload : dict[str , Any] , secret : str) -> str :
    payload_json = json.dumps(payload , separators=("," , ":"))
    payload_b64 = base64.urlsafe_b64encode(payload_json.encode()).decode().rstrip("=")
    return f"{payload_b64}.{_sign(payload_b64, secret)}"

def _b64_decode(text : str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * ((4 - len(text) % 4) % 4))

def verify_token(token : str , secret : str , browser_epoch : int) -> VerifyResult:
    if "." not in token :
        return VerifyResult(ok = False , reason = VerifyReason.MALFORMED)
    payload_b64 , sig = token.rsplit("." , 1)
    if not hmac.compare_digest(sig, _sign(payload_b64, secret)):
        return VerifyResult(ok = False , reason = VerifyReason.INVALID_SIGNATURE)
    try : 
        payload = json.loads(_b64_decode(payload_b64))
    except ValueError:
        return VerifyResult(ok=False, reason=VerifyReason.MALFORMED)
    if not isinstance(payload, dict):
        return VerifyResult(ok=False, reason=VerifyReason.MALFORMED)
    scope = payload.get("scope")
    if scope == TokenScope.BROWSER:
        exp = payload.get("exp")
        epoch = payload.get("epoch")
        if not isinstance(exp, int) or not isinstance(epoch, int):
            return VerifyResult(ok=False, reason=VerifyReason.MALFORMED)
        if now_ms() > exp:
            return VerifyResult(ok=False, reason=VerifyReason.EXPIRED)
        if epoch != browser_epoch:
            return VerifyResult(ok=False, reason=VerifyReason.EPOCH_MISMATCH)
    elif scope == TokenScope.CLI:
        if "exp" in payload:
            return VerifyResult(ok=False, reason=VerifyReason.MALFORMED)
    else:
        return VerifyResult(ok=False, reason=VerifyReason.MALFORMED)

    return VerifyResult(ok=True, payload=payload)
   

def mint_token(scope : TokenScope , secret : str , browser_epoch  : int = 0 , exp_ms : int | None = None) -> str :
    payload : dict[str , Any] = {"iat" : now_ms() , "scope" : scope}
    if scope == TokenScope.BROWSER:
        cap = now_ms() + BROWSER_TTL_MS
        payload["exp"] = min(exp_ms , cap) if exp_ms is not None else cap
        payload["epoch"] = browser_epoch
    return _mint_payload(payload , secret)

class AuthState:
    def __init__(self , secret : str , browser_epoch : int):
        self.secret = secret
        self.browser_epoch = browser_epoch
        self._revoked : set[str] = set()
        self._browser_sessions : dict[str , BrowserSession] = {}

    def mint(self, scope: TokenScope, exp_ms: int | None = None) -> str:
        token = mint_token(scope, self.secret, self.browser_epoch, exp_ms)
        if scope == TokenScope.BROWSER:
            token_id = token.split(".", 1)[0]
            result = verify_token(token, self.secret, self.browser_epoch)
            if result.ok and result.payload is not None:
                self._browser_sessions[token_id] = BrowserSession(
                    token_id=token_id,
                    issued_at=result.payload["iat"],
                    expires_at=result.payload["exp"],
                )
        return token



    def verify(self, token: str) -> VerifyResult:
        result = verify_token(token, self.secret, self.browser_epoch)
        if not result.ok:
            return result
        token_id = token.split(".", 1)[0]
        if token_id in self._revoked:
            return VerifyResult(ok=False, reason=VerifyReason.REVOKED)
        return result

    def active_browser_sessions(self) -> list[BrowserSession]:
        now = now_ms()
        alive: list[BrowserSession] = []
        stale: list[str] = []
        for token_id, session in self._browser_sessions.items():
            if token_id in self._revoked or session.expires_at <= now:
                stale.append(token_id)
            else:
                alive.append(session)
        for token_id in stale:
            self._browser_sessions.pop(token_id, None)
        alive.sort(key=lambda s: s.issued_at, reverse=True)
        return alive

    def revoke_session(self, token_id: str) -> bool:
        if token_id not in self._browser_sessions:
            return False
        self._revoked.add(token_id)
        return True

    def revoke_all(self) -> int:
        self.browser_epoch += 1
        self._browser_sessions.clear()
        return self.browser_epoch



