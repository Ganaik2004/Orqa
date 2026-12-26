import pytest

from orqa.daemon.events import ServerEvent
from orqa.daemon.ws_protocol import (
    error_message,
    opened_message,
    output_message,
    parse_client_message,
    pong_message,
    ws_message_from_event,
)


def test_event_becomes_a_wire_message():
    event = ServerEvent(type = "session:state" , payload = {"sessionId" : "s1" , "state" : "working"})
    assert ws_message_from_event(event) == {"type" : "session:state" , "sessionId" :"s1" , "state" : "working"}

def test_session_events_nest_their_payload():
    event = ServerEvent(type = "session:created" , payload = {"id" : "s1" , "type" : "agent" , "state" : "working"})
    assert ws_message_from_event(event) == {"type" : "session:created" , "session" : {"id" : "s1" , "type" : "agent" , "state" : "working"}}
    updated = ServerEvent(type = "session:updated" , payload = {"id" : "s1" , "type" : "agent"})
    assert ws_message_from_event(updated) == {"type" : "session:updated" , "session" : {"id" : "s1" , "type" : "agent"}}

def test_payload_type_key_is_refused():
    event = ServerEvent(type = "session:state" , payload = {"type" : "sneaky" , "state" : "working"})
    with pytest.raises(ValueError , match = "must not carry"):
        ws_message_from_event(event)


def test_pong_message():
    assert pong_message() == {"type" : "pong"}

def test_parse_subscribe():
    msg = parse_client_message('{"type" : "subscribe" , "sessionIds" : ["s1" , "s2"]}')
    assert msg.type == "subscribe"
    assert msg.payload == {"sessionIds" : ["s1" , "s2"]}


def test_parse_unsubscribe():
    msg = parse_client_message('{"type" : "unsubscribe" , "sessionIds" : ["s1"]}')
    assert msg.type == "unsubscribe"
    assert msg.payload == {"sessionIds" : ["s1"]}


def test_parse_ping_has_no_payload():
    msg = parse_client_message('{"type" : "ping"}')
    assert msg.type == "ping"
    assert msg.payload == {}


def test_parse_keeps_unknown_payload_fields():
    msg = parse_client_message('{"type" : "ping" , "futureField" : 1}')
    assert msg.payload == {"futureField" : 1}

def test_parse_rejects_non_json():
    with pytest.raises(ValueError , match = "not valid JSON"):
        parse_client_message("hello, this is not json {")


def test_parse_rejects_a_json_array():
    with pytest.raises(ValueError , match = "JSON object"):
        parse_client_message('["type" , "ping"]')


def test_parse_rejects_missing_type():
    with pytest.raises(ValueError , match = "non-empty 'type'"):
        parse_client_message('{"sessionIds" : ["s1"]}')


def test_parse_rejects_bad_session_ids():
    with pytest.raises(ValueError , match = "list of strings"):
        parse_client_message('{"type" : "subscribe" , "sessionIds" : "s1"}')


def test_parse_rejects_unknown_type():
    with pytest.raises(ValueError , match = "unknown message type"):
        parse_client_message('{"type" : "bogus:type" , "hello" : 1}')

def test_parse_session_open():
    msg = parse_client_message('{"type" : "session:open" , "sessionId" : "s1" , "cols" : 120 , "rows" : 30}')
    assert msg.type == "session:open"
    assert msg.payload == {"sessionId" : "s1" , "cols" : 120 , "rows" : 30}


def test_parse_session_resize():
    msg = parse_client_message('{"type" : "session:resize" , "sessionId" : "s1" , "cols" : 140 , "rows" : 35}')
    assert msg.type == "session:resize"
    assert msg.payload == {"sessionId" : "s1" , "cols" : 140 , "rows" : 35}


def test_parse_session_open_rejects_zero_size():
    with pytest.raises(ValueError , match = "1..1000"):
        parse_client_message('{"type" : "session:open" , "sessionId" : "s1" , "cols" : 0 , "rows" : 30}')


def test_parse_session_open_rejects_absurd_size():
    with pytest.raises(ValueError , match = "1..1000"):
        parse_client_message('{"type" : "session:open" , "sessionId" : "s1" , "cols" : 9999 , "rows" : 30}')


def test_parse_session_open_rejects_non_number_size():
    with pytest.raises(ValueError , match = "'cols'"):
        parse_client_message('{"type" : "session:open" , "sessionId" : "s1" , "cols" : "wide" , "rows" : 30}')


def test_parse_session_open_rejects_bool_size():
    with pytest.raises(ValueError , match = "'cols'"):
        parse_client_message('{"type" : "session:open" , "sessionId" : "s1" , "cols" : true , "rows" : 30}')


def test_parse_session_input():
    msg = parse_client_message('{"type" : "session:input" , "sessionId" : "s1" , "data" : "n"}')
    assert msg.payload == {"sessionId" : "s1" , "data" : "n"}


def test_parse_session_input_allows_empty_data():
    msg = parse_client_message('{"type" : "session:input" , "sessionId" : "s1" , "data" : ""}')
    assert msg.payload == {"sessionId" : "s1" , "data" : ""}


def test_parse_session_input_rejects_non_string_data():
    with pytest.raises(ValueError , match = "'data'"):
        parse_client_message('{"type" : "session:input" , "sessionId" : "s1" , "data" : 42}')


def test_parse_session_close():
    msg = parse_client_message('{"type" : "session:close" , "sessionId" : "s1"}')
    assert msg.type == "session:close"
    assert msg.payload == {"sessionId" : "s1"}


def test_parse_terminal_messages_need_session_id():
    with pytest.raises(ValueError , match = "non-empty 'sessionId'"):
        parse_client_message('{"type" : "session:close" , "sessionId" : ""}')


def test_opened_message():
    assert opened_message("s1") == {"type" : "session:opened" , "sessionId" : "s1"}


def test_output_message():
    assert output_message("s1" , "hello\r\n") == {"type" : "session:output" , "sessionId" : "s1" , "chunk" : "hello\r\n"}


def test_error_message():
    assert error_message("s1" , "not running" , "gone") == {"type" : "session:error" , 
                                                            "sessionId" : "s1" , "message" : "not running" , "reason" : "gone"}


def test_error_message_refuses_unknown_reason():
    with pytest.raises(ValueError , match = "reason must be"):
        error_message("s1" , "boom" , "maybe")