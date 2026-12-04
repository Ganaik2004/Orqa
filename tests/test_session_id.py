import re

import pytest

from orqa.session_id import generate_session_id, tmux_name_for_session


def test_generate_session_id_agent_format():
    sid = generate_session_id("ma-1", "a")
    assert re.fullmatch(r"ma-1-a-[0-9a-f]{8}", sid), sid


def test_generate_session_id_terminal_kind():
    sid = generate_session_id("ma-1", "t")
    assert re.fullmatch(r"ma-1-t-[0-9a-f]{8}", sid), sid


def test_generate_session_id_hex_is_lowercase():
    sid = generate_session_id("ma-1", "a")
    hexpart = sid.rsplit("-", 1)[1]
    assert hexpart == hexpart.lower()


def test_generate_session_id_unique():
    ids = {generate_session_id("ma-1", "a") for _ in range(1000)}
    assert len(ids) == 1000


def test_tmux_name_for_session_prefix():
    assert tmux_name_for_session("ma-1-a-00112233") == "orqa-ma-1-a-00112233"

def test_generate_session_id_rejects_unknown_kind():
    with pytest.raises(ValueError):
        generate_session_id("ma-1", "x")