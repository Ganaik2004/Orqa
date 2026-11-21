from typing import Optional

from pydantic import BaseModel , ConfigDict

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
    default_branch: Optional[str] = None
    created_at: str
    hidden: bool = False

    def to_wire(self) -> dict:
        return self.model_dump(by_alias=True, exclude_none=True)


