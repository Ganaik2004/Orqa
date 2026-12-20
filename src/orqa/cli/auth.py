import typer

from orqa.cli.client import post
from orqa.cli.output import success

app = typer.Typer(name="auth", help="Log the browser client in.")


@app.command("login")
def login() -> None:
    body = post("/auth/login").json()
    success("One-time code ready. Type it into the web client's login form:")
    typer.echo(f"This code expires in {body['expiresInMs'] // 60000} minutes.")
    typer.echo(body["code"])


