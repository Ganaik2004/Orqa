from pathlib import Path

import typer

from orqa.agents.modes import add_mode, ensure_starter_modes, load_modes, remove_mode, resolve_mode
from orqa.cli.output import die, print_json, print_table, success

app = typer.Typer(name = "mode" , help = "Manage agent modes.")

@app.command("ls")
def ls(json : bool = typer.Option(False , "--json" , help = "Enter a single JSON value.")) -> None:
    ensure_starter_modes()
    modes = load_modes()
    if json :
        print_json([m.to_wire() for m in modes])

    rows = [[m.id , m.name , m.cli , m.model or ""] for m in modes]

    print_table(["ID" , "Name" , "CLI" , "Model"] , rows)


@app.command("add")
def add( name: str = typer.Option(..., "--name", help="Mode name (1-64 chars)."),
        cli: str = typer.Option("command-code", "--cli", help="Agent CLI for this mode."),
        context: str | None = typer.Option(None, "--context", help="Behavior instructions."),
        context_file: str | None = typer.Option(None, "--context-file", help="Read context from a file."),
        model: str | None = typer.Option(None, "--model", help="Optional model identifier."),) -> None:
    if context_file is not None:
        try :
            context = Path(context_file).read_text(encoding="utf-8")
        except OSError as e:
            die(f"Cannot read the context file : {e}" , 1)

    if context is None:
        die("Provide --context or --context-file" , 1)

    try:
        mode = add_mode(name = name , cli = cli , context=context , model = model)
    except ValueError as e:
        die(str(e) , 1)

    success(f"Mode added : {mode.name}")
    print(mode.id)

@app.command("rm")
def rm(mode_ref: str = typer.Argument(..., help="Mode id or name.")) -> None:
    mode = resolve_mode(mode_ref)
    if mode is None :
        die(f"Mode '{mode_ref}' not found.",2)

    remove_mode(mode.id)
    success(f"Remove mode : {mode.name}")






