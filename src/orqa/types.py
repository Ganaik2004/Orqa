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
