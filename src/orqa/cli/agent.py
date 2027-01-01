import typer

from orqa.cli.client import _send

app = typer.Typer()


@app.command()
def send(session_id: str, text: str):
    """Send a message to an agent session."""
    resp = _send("POST", f"/sessions/{session_id}/messages", json={"text": text})
    if resp.status_code == 200:
        typer.echo(f"Sent to {session_id}")
    else:
        typer.echo(f"Error: {resp.status_code} - {resp.text}")
        raise typer.Exit(code=1)