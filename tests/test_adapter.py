

from orqa.agents.adapter import (
    PROTOCOL_VERSION,
    AgentCapabilities,
    ClientCapabilities,
    FsCapabilities,
    InitializeParams,
    InitializeRequest,
    InitializeResponse,
)

# ---------- FsCapabilities ----------

def test_fs_capabilities_defaults_both_true():
    caps = FsCapabilities()
    assert caps.read_text_file is True
    assert caps.write_text_file is True


def test_fs_capabilities_serializes_camel_case():
    caps = FsCapabilities()
    dumped = caps.model_dump(by_alias=True)
    assert "readTextFile" in dumped
    assert "writeTextFile" in dumped
    assert dumped["readTextFile"] is True


# ---------- ClientCapabilities ----------

def test_client_capabilities_has_fs():
    caps = ClientCapabilities()
    assert caps.fs.read_text_file is True
    assert caps.fs.write_text_file is True


def test_client_capabilities_has_no_terminal():
    caps = ClientCapabilities()
    dumped = caps.model_dump(by_alias=True)
    assert "terminal" not in dumped


def test_client_capabilities_parses_from_json():
    raw = {"fs": {"readTextFile": True, "writeTextFile": False}}
    caps = ClientCapabilities.model_validate(raw)
    assert caps.fs.read_text_file is True
    assert caps.fs.write_text_file is False


# ---------- InitializeRequest ----------

def test_initialize_request_defaults():
    caps = ClientCapabilities()
    params = InitializeParams(protocol_version=PROTOCOL_VERSION,
client_capabilities=caps)
    req = InitializeRequest(id=1, params=params)
    assert req.jsonrpc == "2.0"
    assert req.method == "initialize"
    assert req.id == 1


def test_initialize_request_serializes_camel_case():
    caps = ClientCapabilities()
    params = InitializeParams(protocol_version=PROTOCOL_VERSION,
client_capabilities=caps)
    req = InitializeRequest(id=42, params=params)
    dumped = req.model_dump(by_alias=True)
    assert dumped["params"]["protocolVersion"] == PROTOCOL_VERSION
    assert "clientCapabilities" in dumped["params"]
    assert "terminal" not in dumped["params"]["clientCapabilities"]


def test_initialize_request_round_trips():
    caps = ClientCapabilities()
    params = InitializeParams(protocol_version=PROTOCOL_VERSION,
client_capabilities=caps)
    req = InitializeRequest(id=7, params=params)
    dumped = req.model_dump(by_alias=True)
    restored = InitializeRequest.model_validate(dumped)
    assert restored.id == 7
    assert restored.params.protocol_version == PROTOCOL_VERSION


# ---------- InitializeResponse ----------

def test_initialize_response_parses_agent_capabilities():
    raw = {
        "jsonrpc": "2.0",
        "id": 1,
        "result": {
            "protocolVersion": 1,
            "agentCapabilities": {
                "loadSession": True,
                "promptCapabilities": {
                    "image": False,
                    "audio": False,
                    "embeddedContext": True,
                },
            },
            "agentInfo": {"name": "command-code", "version":
"1.0.0"},
        },
    }
    resp = InitializeResponse.model_validate(raw)
    assert resp.result.agent_info["name"] == "command-code"
    assert resp.result.agent_capabilities.load_session is True
    assert resp.result.agent_capabilities.prompt_capabilities.embedded_context is True


def test_initialize_response_defaults_load_session_false():
    raw = {
        "jsonrpc": "2.0",
        "id": 2,
        "result": {
            "protocolVersion": 1,
            "agentCapabilities": {},
        },
    }
    resp = InitializeResponse.model_validate(raw)
    assert resp.result.agent_capabilities.load_session is False


# ---------- AgentCapabilities ----------

def test_agent_capabilities_prompt_defaults_all_false():
    caps = AgentCapabilities()
    assert caps.prompt_capabilities.image is False
    assert caps.prompt_capabilities.audio is False
    assert caps.prompt_capabilities.embedded_context is False


# ---------- Protocol version ----------

def test_protocol_version_is_int():
    assert isinstance(PROTOCOL_VERSION, int)
    assert PROTOCOL_VERSION >= 1