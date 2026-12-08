from enum import StrEnum

from pydantic import BaseModel, ConfigDict

""" The Database  , Json accept the CamelCase format while python object need snake_case """


def _to_camel(name: str) -> str:
    first, *rest = name.split("_")
    return first + "".join(part.capitalize() for part in rest)


class Project(BaseModel):
    model_config = ConfigDict(alias_generator=_to_camel, populate_by_name=True)
    id: str
    name: str
    path: str
    prefix: str
    is_git: bool
    default_branch: str | None = None
    created_at: str
    hidden: bool = False

    def to_wire(self) -> dict:
        return self.model_dump(by_alias=True, exclude_none=True)


class Worktree(BaseModel):
    model_config = ConfigDict(alias_generator=_to_camel, populate_by_name=True)
    id: str
    project_id: str
    name: str | None = None
    branch: str
    branch_is_placeholder: bool = False
    base_branch: str | None = None
    base_sha: str | None = None
    created_at: str
    pinned_at: str | None = None
    hidden_at: str | None = None
    sort_order: float

    def to_wire(self) -> dict:
        return self.model_dump(by_alias=True, exclude_none=True)




class LifecycleState(StrEnum):
    NOT_STARTED = "not_started"
    WORKING = "working"
    IDLE = "idle"
    WAITING_FOR_HUMAN = "waiting_for_human"
    DONE = "done"
    EXITED = "exited"


class SessionType(StrEnum):
    AGENT = "agent"
    TERMINAL = "terminal"


class SessionNameSource(StrEnum):
    AUTO = "auto"
    USER = "user"


class Channel(StrEnum):
    TMUX = "tmux"
    PTY = "pty"
    JSON = "json"


class Session(BaseModel):
    model_config = ConfigDict(alias_generator=_to_camel, populate_by_name=True)
    id: str
    worktree_id: str | None = None
    project_id: str
    is_main: bool = False
    sort_order: float
    type: SessionType
    mode_id: str | None = None
    name: str | None = None
    name_source: SessionNameSource | None = None
    tmux_name: str
    use_tmux: bool
    channel: Channel | None = None
    state: LifecycleState
    reason: str | None = None
    last_transition_at: str
    transcript_kind: str | None = None
    transcript_path: str | None = None
    agent_chat_id: str | None = None
    model_override: str | None = None
    pinned_at: str | None = None
    initial_prompt: str | None = None
    archived_at: str | None = None
    handoff_summary: str | None = None

    def to_wire(self) -> dict:
        return self.model_dump(mode="json", by_alias=True, exclude_none=True)



class Mode(BaseModel):
    model_config = ConfigDict(alias_generator=_to_camel,populate_by_name=True)
    id : str
    name : str
    cli : str
    context : str 
    created_at : str
    model : str | None = None

    def to_wire(self) -> dict:
        return self.model_dump(by_alias=True , exclude_none = True)



