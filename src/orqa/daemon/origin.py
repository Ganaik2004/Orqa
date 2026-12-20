import ipaddress
import os

ALLOWED_ORIGINS_ENV = "ORQA_ALLOWED_ORIGINS"

def _extra_origins() -> set[str]:
    raw = os.environ.get(ALLOWED_ORIGINS_ENV , "")
    return {o.strip().rstrip("/").lower()  for o in raw.split(",") if o.strip()}

def origin_allowed(origin : str , host : str | None) -> bool:
    origin = origin.strip().rstrip("/").lower()
    if origin in _extra_origins():
        return True
    if "://" not in origin:
        return False
    scheme, authority = origin.split("://", 1)
    if scheme not in ("http", "https"):
        return False
    if not authority or any(c in authority for c in "/@?#"):
        return False
    if host is None:
        return False
    return authority == host.strip().lower() and host_allowed(host)
    


def host_allowed(host : str) -> bool:
    host = host.strip().lower()
    if host.startswith("["):
        end = host.find("]")
        if end == -1:
            return False
        host = host[1:end]
    else:
        host = host.split(":", 1)[0]
    if host == "localhost":
        return True
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return False
    if ip.is_loopback:
        return True
    if ip.version == 4:
        octets = ip.packed
        return (
            octets[0] == 10
            or (octets[0] == 172 and 16 <= octets[1] <= 31)
            or (octets[0] == 192 and octets[1] == 168)
        )
    return ip.is_private
