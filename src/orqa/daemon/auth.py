import base64
import hashlib
import hmac
import json
import secrets
from typing import Any


def new_secret() -> str :
    return secrets.token_hex(32)

def _sign(payload_b64 : str , secret : str ) -> str :
    return hmac.new(secret.encode() , payload_b64.encode() , hashlib.sha256).hexdigest()

def mint_token(payload : dict[str , Any] , secret : str) -> str :
    payload_json = json.dumps(payload , separators=("," , ":"))
    payload_b64 = base64.urlsafe_b64encode(payload_json.encode()).decode().rstrip("=")
    return f"{payload_b64}.{_sign(payload_b64, secret)}"

def _b64_decode(text : str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * ((4 - len(text) % 4) % 4))

def verify_token(token : str , secret : str) -> dict[str , Any] | None:
    if "." not in token:
        return None
    payload_b64 , sig = token.rsplit("." , 1)
    if not hmac.compare_digest(sig , _sign(payload_b64 , secret)):
        return None
    try : 
        return json.loads(_b64_decode(payload_b64))
    except ValueError:
        return None



