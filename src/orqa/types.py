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
    repo_path: str
    prefix: str
    created_at: str
    hidden: bool = False

    def to_wire(self) -> dict:
        return self.model_dump(by_alias=True, exclude_none=True)

class WorktreeStatus(StrEnum):
    ACTIVE = "active"
    DONE = "done"

class Worktree(BaseModel):
    model_config = ConfigDict(alias_generator=_to_camel, populate_by_name=True)
    id: str
    project_id: str
    name: str | None = None
    label : str 
    branch: str
    base_branch: str | None = None
    path : str
    status : WorktreeStatus = WorktreeStatus.ACTIVE
    created_at: str
    hidden_at: str | None = None
   
    def to_wire(self) -> dict:
        return self.model_dump(mode = "json",by_alias=True, exclude_none=True)




class LifecycleState(StrEnum):
    NOT_STARTED = "not_started"
    WORKING = "working"
    IDLE = "idle"
    WAITING_FOR_HUMAN = "waiting_for_human"
    DONE = "done"
    EXITED = "exited"


class AgentSession(BaseModel):
    model_config = ConfigDict(alias_generator=_to_camel, populate_by_name=True)
    id: str
    worktree_id: str | None = None
    project_id: str
    name: str | None = None
    cli: str = "claude"
    status: LifecycleState
    acp_session_id: str | None = None
    pid: int | None = None
    rules_source: str | None = None
    exit_reason: str | None = None
    created_at: str
    updated_at: str
    last_activity_at: str

    def to_wire(self) -> dict:
        return self.model_dump(mode="json", by_alias=True, exclude_none=True)


class ChatEventType(StrEnum):
    USER_MESSAGE = "user_message"
    AGENT_MESSAGE = "agent_message"
    TOOL_CALL = "tool_call"
    THINKING = "thinking"
    PLAN = "plan"
    PERMISSION = "permission"
    ERROR = "error"
    SYSTEM = "system"

class ChatEvent(BaseModel):
    model_config = ConfigDict(alias_generator=_to_camel,populate_by_name=True)
    id: str
    session_id: str
    seq: int
    rev: int = 1
    type: ChatEventType
    content: dict
    delivery_state: str | None = None
    created_at: str

    def to_wire(self) -> dict:
        return self.model_dump(mode="json", by_alias=True, exclude_none=True)

class PermissionStatus(StrEnum):
    PENDING = "pending"
    APPROVED = "approved"
    DENIED = "denied"
    EXPIRED = "expired"


class PermissionRequest(BaseModel):
    model_config = ConfigDict(alias_generator=_to_camel, populate_by_name=True)
    id: str
    session_id: str
    request: dict
    status: PermissionStatus
    created_at: str
    resolved_at: str | None = None

    def to_wire(self) -> dict:
        return self.model_dump(mode="json", by_alias=True, exclude_none=True)


# class Mode(BaseModel):
#     model_config = ConfigDict(alias_generator=_to_camel,populate_by_name=True)
#     id : str
#     name : str
#     cli : str
#     context : str 
#     created_at : str
#     model : str | None = None

#     def to_wire(self) -> dict:
#         return self.model_dump(by_alias=True , exclude_none = True)



