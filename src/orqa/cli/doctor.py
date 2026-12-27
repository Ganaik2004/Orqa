import typer

from orqa.cli.client import get
from orqa.cli.output import GREEN, RED, RESET, YELLOW, print_json

app = typer.Typer(name="doctor", help="Check the tools orqa depends on.")


def _glyph(status: str) -> str:
    if status == "ok":
        return f"{GREEN}✓{RESET}"
    if status == "timeout":
        return f"{YELLOW}—{RESET}"
    return f"{RED}✗{RESET}"


@app.callback(invoke_without_command=True)
def doctor(json: bool = typer.Option(False, "--json", help="Emit a single JSON value.")) -> None:
    report = get("/doctor").json()

    if json:
        print_json(report)

    typer.echo(f"{report['hostname']} ({report['hostOs']})")
    for check in report["checks"]:
        typer.echo(f"{_glyph(check['status'])} {check['name']}: {check['detail']}")
        if check.get("installHint"):
            typer.echo(f"    fix: {check['installHint']}")