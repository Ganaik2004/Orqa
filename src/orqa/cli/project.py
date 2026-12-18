import os

import typer

from orqa.cli.client import delete, get, post
from orqa.cli.confirm import confirm_by_typing_name
from orqa.cli.output import print_json, print_table, success

app = typer.Typer(name="project", help="Register and manage projects.")


def _resolve_path(path: str) -> str:
    return os.path.abspath(os.path.expanduser(path))


def _sorted_projects(projects: list[dict]) -> list[dict]:
    return sorted(projects, key=lambda p: (p["createdAt"], p["id"]))


@app.command("add")
def add(
    path: str = typer.Argument(..., help="Path to the project directory."),
    name: str | None = typer.Option(None, "--name", help="Display name (defaults to directory basename)."),
    prefix: str | None = typer.Option(None, "--prefix", help="1-6 lowercase alnum prefix."),
) -> None:
    project = post("/projects", {"path": _resolve_path(path), "name": name, "prefix": prefix}).json()
    success(f"Project added: {project['id']}")
    print(project["id"])


@app.command("ls")
def ls(
    json: bool = typer.Option(False, "--json", help="Emit a single JSON value."),
) -> None:
    projects = _sorted_projects(get("/projects").json())

    if json:
        print_json(projects)

    rows = [[p["id"], p["name"], p["path"]] for p in projects]
    print_table(["ID", "Name", "Path"], rows)


@app.command("info")
def info(
    project_id: str = typer.Argument(..., help="Project id."),
    json: bool = typer.Option(False, "--json", help="Emit a single JSON value."),
) -> None:
    project = get(f"/projects/{project_id}").json()

    if json:
        print_json(project)

    rows = [
        ["ID", project["id"]],
        ["Name", project["name"]],
        ["Path", project["path"]],
        ["Prefix", project["prefix"]],
        ["Git", str(project["isGit"]).lower()],
        ["Created", project["createdAt"]],
    ]
    print_table(["Field", "Value"], rows)


@app.command("rm")
def rm(project_id: str = typer.Argument(..., help="Project id.")) -> None:
    confirm_by_typing_name(
        project_id,
        f'This will delete project "{project_id}" and all its worktrees/sessions.',
    )

    delete(f"/projects/{project_id}")
    success(f"Project removed: {project_id}")
