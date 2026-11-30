import time
from datetime import UTC, datetime


def now_ms() -> int:
    return int(time.time() * 1000)

def now_iso() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%S.000Z")


