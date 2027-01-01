from abc import ABC, abstractmethod
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class FsCapabilities(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    read_text_file: bool = Field(default=True, alias="readTextFile")
    write_text_file: bool = Field(default=True, alias="writeTextFile")


class ClientCapabilities(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    fs: FsCapabilities = Field(default_factory=FsCapabilities)


class PromptCapabilities(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    image: bool = False
    audio: bool = False
    embedded_context: bool = Field(default=False, alias="embeddedContext")


class AgentCapabilities(BaseModel):
    """Capabilities the agent reports during initialize."""

    model_config = ConfigDict(populate_by_name=True)

    load_session: bool = Field(default=False, alias="loadSession")
    prompt_capabilities: PromptCapabilities = Field(
        default_factory=PromptCapabilities, alias="promptCapabilities"
    )


class ClientInfo(BaseModel):
    """Identifies the client to the agent."""

    model_config = ConfigDict(populate_by_name=True)

    name: str = "orqa"
    version: str = "0.0.1"


class InitializeParams(BaseModel):
    """The params object inside an initialize request."""

    model_config = ConfigDict(populate_by_name=True)

    protocol_version: int = Field(alias="protocolVersion")
    client_capabilities: ClientCapabilities = Field(alias="clientCapabilities")
    client_info: ClientInfo | None = Field(default=None, alias="clientInfo")


class InitializeRequest(BaseModel):
    """A full JSON-RPC initialize request."""

    model_config = ConfigDict(populate_by_name=True)

    jsonrpc: str = "2.0"
    id: int
    method: str = "initialize"
    params: InitializeParams


class InitializeResult(BaseModel):
    """The result object inside an initialize response."""

    model_config = ConfigDict(populate_by_name=True)

    protocol_version: int = Field(alias="protocolVersion")
    agent_capabilities: AgentCapabilities = Field(alias="agentCapabilities")
    agent_info: dict[str, str] | None = Field(default=None, alias="agentInfo")


class InitializeResponse(BaseModel):
    """A full JSON-RPC initialize response."""

    model_config = ConfigDict(populate_by_name=True)

    jsonrpc: str = "2.0"
    id: int
    result: InitializeResult

class NewSessionParams(BaseModel):
    """Params for session/new."""

    model_config = ConfigDict(populate_by_name=True)

    cwd: str
    mcp_servers: list[Any] = Field(default_factory=list, alias="mcpServers")


class NewSessionResult(BaseModel):
    """Result of session/new."""

    model_config = ConfigDict(populate_by_name=True)

    session_id: str = Field(alias="sessionId")

class SetModeParams(BaseModel):
    """Params for session/set_mode."""

    model_config = ConfigDict(populate_by_name=True)

    session_id: str = Field(alias="sessionId")
    mode_id: str = Field(alias="modeId")


class PromptTurnOutcome(BaseModel):
    """Outcome of a completed prompt turn."""

    model_config = ConfigDict(populate_by_name=True)

    stop_reason: str = Field(alias="stopReason")
    usage: dict[str, Any] | None = None

class PromptTurn:
    """Handle to an in-flight prompt turn.

    `updates` is an async iterator yielding raw session/update dicts.
    `result` is a future resolving to the turn outcome.
    """

    def __init__(self, updates, result , out_of_band = None):
        self.updates = updates
        self.result = result
        self.out_of_band = out_of_band

class AgentAdapter(ABC):
    """Abstract interface for talking to an agent CLI via ACP.

    Only the Command Code implementation knows about 'cmd'.
    Everything else depends on this interface.
    """

    @abstractmethod
    async def initialize(self) -> InitializeResult:
        """Perform the ACP handshake. Return the agent's capabilities."""
        ...

    @abstractmethod
    async def new_session(self, cwd: str) -> NewSessionResult:
        """Create a new agent session. Return its session ID."""
        ...

    @abstractmethod
    async def set_mode(self, session_id: str, mode_id: str) -> None:
        """Set the operating mode for a session (e.g. 'default')."""
        ...

    @abstractmethod
    async def send_prompt(self, session_id: str, prompt: str) -> PromptTurn:
        """Send a prompt. Return a PromptTurn handle immediately."""
        ...

    @abstractmethod
    async def cancel(self, session_id: str) -> None:
        """Cancel the active prompt for a session."""
        ...


PROTOCOL_VERSION = 1