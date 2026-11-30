import re
import time

from orqa.timeutil import now_iso, now_ms


def test_now_iso_is_iso8601_utc_with_z():
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.000Z",
now_iso())


def test_now_ms_is_epoch_milliseconds():
    before = int(time.time() * 1000)
    value = now_ms()
    after = int(time.time() * 1000)
    assert before <= value <= after
