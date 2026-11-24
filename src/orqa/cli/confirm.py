import sys

from orqa.cli.output import die


def confirm_by_typing_name(name: str, warning: str) -> None:
    print(warning, file=sys.stderr)
    print(f'Type "{name}" to confirm: ', end="", file=sys.stderr, flush=True)
    line = sys.stdin.readline()
    if line.rstrip("\r\n") != name:
        die("Cancelled.", 1)
