import os

import typer

from orqa.cli.common import open_store
from orqa.cli.confirm import confirm_by_typing_name
from orqa.cli.output import die, print_json, print_table, success
from orqa.errors import CliError, NotFoundError
from orqa.services.project_service import add_project
from orqa.types import Project

app = typer.Typer(name="project", help="Register and manage projects.")





def _resolve_path(path: str) -> str:
    return os.path.abspath(os.path.expanduser(path))


def _sorted_projects(projects: list[Project]) -> list[Project]:
    return sorted(projects, key=lambda p: (p.created_at, p.id))


@app.command("add")
def add(
    path: str = typer.Argument(..., help="Path to the project directory."),
    name: str | None = typer.Option(
        None, "--name", help="Display name (defaults to directory basename)."
    ),
    prefix: str | None = typer.Option(None, "--prefix", help="1-6 lowercase alnum prefix."),
) -> None:
    try:
        project = _add_project(_resolve_path(path), name, prefix)
    except CliError as e:
        die(e.message, int(e.exit_code))

    success(f"Project added: {project.id}")
    print(project.id)


@app.command("ls")
def ls(
    json: bool = typer.Option(False, "--json", help="Emit a single JSON value."),
) -> None:
    store = open_store()
    try:
        projects = store.get_all_projects()
    finally:
        store.close()

    projects = _sorted_projects(projects)

    if json:
        print_json([p.to_wire() for p in projects])

    rows = [[p.id, p.name, p.path] for p in projects]
    print_table(["ID", "Name", "Path"], rows)


@app.command("info")
def info(
    project_id: str = typer.Argument(..., help="Project id."),
    json: bool = typer.Option(False, "--json", help="Emit a single JSON value."),
) -> None:
    store = open_store()
    try:
        project = store.get_project(project_id)
    finally:
        store.close()

    if project is None:
        die(f"Project '{project_id}' not found", 2)

    if json:
        print_json(project.to_wire())

    rows = [
        ["ID", project.id],
        ["Name", project.name],
        ["Path", project.path],
        ["Prefix", project.prefix],
        ["Git", str(project.is_git).lower()],
        ["Created", project.created_at],
    ]
    print_table(["Field", "Value"], rows)


@app.command("rm")
def rm(
    project_id: str = typer.Argument(..., help="Project id."),
) -> None:
    confirm_by_typing_name(
        project_id,
        f'This will delete project "{project_id}" and all its worktrees/sessions.',
    )

    store = open_store()

    try:
        store.delete_project(project_id)
    except NotFoundError as e:
        die(e.message, 2)
    finally:
        store.close()
    success(f"Project removed: {project_id}")


def _add_project(path: str, name: str | None, prefix: str | None) -> Project:
    store = open_store()
    try:
        return add_project(store, path, name, prefix)
    finally:
        store.close()

