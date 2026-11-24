import typer

from orqa import __version__
from orqa.cli import project

app = typer.Typer(
    name="orqa",
    help="Local-first orchestrator for parallel AI coding agents.",
    no_args_is_help=True,
)

app.add_typer(project.app, name="project")


@app.callback(invoke_without_command=True)  # 1
def main_callback(
    ctx: typer.Context,  # 2
    version: bool = typer.Option(False, "--version"),
) -> None:
    if version:  # 3
        typer.echo(__version__)
        raise typer.Exit()
    if ctx.invoked_subcommand is None:  # 4
        typer.echo(ctx.get_help())
        raise typer.Exit()


def main() -> None:
    app()


if __name__ == "__main__":
    main()
