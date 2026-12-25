from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from orqa.daemon.events import ServerEvent
from orqa.errors import CliError, ExitCode, NotFoundError
from orqa.services.project_service import add_project, get_project, list_projects, remove_project

router = APIRouter(prefix = "/projects" , tags=["projects"])

class ProjectAddBody(BaseModel):
    path : str 
    name : str | None = None
    prefix : str | None = None

def _raise_http(e : CliError) -> None:
    status = {ExitCode.NOT_FOUND : 404 , ExitCode.CONFLICT : 409}.get(e.exit_code , 400)

    raise HTTPException(status_code=status , detail=e.message)

@router.get("")
def projects_list(request : Request) -> list[dict]:
    return [p.to_wire() for p in list_projects(request.app.state.store)]

@router.post("")
def projects_add(request : Request , body : ProjectAddBody) -> dict:
    try : 
        project = add_project(request.app.state.store , body.path , body.name , body.prefix)

    except CliError as e:
        _raise_http(e)
    request.app.state.bus.publish(ServerEvent(type =  "project:created" , payload = project.to_wire()))
    return project.to_wire()

@router.get("/{project_id}")
def projects_info(request : Request , project_id : str) -> dict:
    project = get_project(request.app.state.store , project_id)
    if project is None:
        raise HTTPException(status_code=404 , detail=f"Project '{project_id}' not found.")

    return project.to_wire()

@router.delete("/{project_id}")
def projects_remove(request : Request , project_id : str) -> dict:
    try:
        remove_project(request.app.state.store , project_id)
    except NotFoundError as e:
        raise HTTPException(status_code=404 , detail=e.message) from e
    request.app.state.bus.publish(ServerEvent(type =  "project:deleted" , payload = {"projectId" : project_id}))
    return {"removed" : project_id}





