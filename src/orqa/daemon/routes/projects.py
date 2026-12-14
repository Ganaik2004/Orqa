from fastapi import APIRouter , HTTPException , Request
from pydantic import BaseModel

from orqa.errors import CliError , ExitCode , NotFoundError
from orqa.services.project_service import add_project , get_project , list_projects , remove_project

# router = APIRouter(prefix = )