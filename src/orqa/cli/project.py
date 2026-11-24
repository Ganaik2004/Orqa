import os
import time

import typer

from orqa.cli.confirm import confirm_by_typing_name
from orqa.cli.output import die, print_json, print_table, success
from orqa.errors import CliError, ConflictError, NotFoundError
from orqa.git_utils.prefix import PrefixError, generate_project_prefix, make_unique_prefix
from orqa.git_utils.repo import detect_default_branch, is_git_repo
from orqa.git_utils.slugify import is_safe_project_id, slugify
from orqa.store.store import Store
from orqa.types import Project

app = typer.Typer(name="project", help="Register and manage projects.")


def _now_iso() -> str:
    return str(int(time.time() * 1000))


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
    store = Store()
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
    store = Store()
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

    store = Store()

    try:
        store.delete_project(project_id)
    except NotFoundError as e:
        die(e.message, 2)
    finally:
        store.close()
    success(f"Project removed: {project_id}")


def _add_project(path: str, name: str | None, prefix: str | None) -> Project:
    if not path.strip():
        raise CliError("Path must not be empty.")

    if prefix is not None:
        valid = (
            bool(prefix)
            and len(prefix) <= 6
            and all(c.isascii() and (c.islower() or c.isdigit()) for c in prefix)
        )
        if not valid:
            raise CliError(
                f"Invalid prefix '{prefix}'. Prefix must be 1-6 lowercase alphanumeric characters."
            )

    if not os.path.isabs(path):
        raise CliError(f"Path must be absolute. Got: '{path}'")

    if not os.path.exists(path):
        raise CliError(f"Path does not exist or is not accessible: '{path}'")

    if not os.path.isdir(path):
        raise CliError(f"'{path}' is not a directory")

    store = Store()

    try:
        all_projects = store.get_all_projects()

        for existing in all_projects:
            if existing.path == path:
                raise ConflictError(
                    f"This directory is already registered as project '{existing.id}'.", existing.id
                )

        is_git = is_git_repo(path)
        display_name = name if name is not None else (os.path.basename(path) or path)
        project_id = slugify(display_name)
        if not is_safe_project_id(project_id):
            raise CliError(f"Invalid project id derived from '{display_name}'.")
        if store.get_project(project_id) is not None:
            raise ConflictError(
                f"Project '{project_id}' already exists. Use a different name.", project_id
            )

        def prefix_taken(pfx: str) -> bool:
            return any(p.prefix == pfx for p in all_projects)

        if prefix is not None:
            collision = next((p for p in all_projects if p.prefix == prefix), None)
            if collision is not None:
                raise ConflictError(
                    f"Prefix '{prefix}' already used by project '{collision.id}'."
                    " Choose a different prefix.",
                    collision.id,
                )
            wanted_prefix = prefix

        else:
            try:
                wanted_prefix = make_unique_prefix(
                    generate_project_prefix(project_id), prefix_taken
                )
            except PrefixError as e:
                raise CliError(str(e)) from e

        default_branch = None
        if is_git:
            default_branch = detect_default_branch(path)
            if default_branch is None:
                raise CliError(
                    f"Could not detect default branch for '{path}'. Pass --default-branch=<name>."
                )

        record = Project(
            id=project_id,
            name=project_id,
            path=path,
            prefix=wanted_prefix,
            is_git=is_git,
            default_branch=default_branch,
            created_at=_now_iso(),
            hidden=False,
        )

        store.add_project(record)

    finally:
        store.close()

    return record
