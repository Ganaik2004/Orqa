
import typer 

from orqa import __version__
from orqa.cli import project

app = typer.Typer(
    name = "orqa",
    help="Local-first orchestrator for parallel AI coding agents.",
    no_args_is_help=True,
)

app.add_typer(project.app , name = "project")

@app.callback()
def main_callback(
    version: bool = typer.Option(False, "--version", help="Print version and exit."),) -> None:
    """orqa — local-first orchestrator for parallel AI coding agents."""
    if version:
        typer.echo(__version__)
        raise typer.Exit()


def main()-> None:
    app()


if __name__ == "__main__":
    main()
