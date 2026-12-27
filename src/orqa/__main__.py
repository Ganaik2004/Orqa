import typer

from orqa import __version__
from orqa.cli import agent, auth, daemon, doctor, mode, project, status, summary, terminal, worktree

app = typer.Typer(
    name="orqa",
    help="Local-first orchestrator for parallel AI coding agents.",
    no_args_is_help=True,
)

app.add_typer(project.app, name="project")
app.add_typer(worktree.app, name="worktree")
app.add_typer(agent.app, name="agent")
app.add_typer(terminal.app, name="terminal")
app.add_typer(mode.app , name = "mode")
app.add_typer(status.app , name = "status")
app.add_typer(summary.app , name="summary")
app.add_typer(daemon.app , name = "daemon")
app.add_typer(auth.app , name = "auth")
app.add_typer(doctor.app, name="doctor")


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
