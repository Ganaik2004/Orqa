import json
import sys
from collections.abc import Sequence
from typing import Any, NoReturn

try:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    sys.stderr.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
except (AttributeError, ValueError):
    pass

GREEN = "\x1b[32m"
RED = "\x1b[31m"
YELLOW = "\x1b[33m"
RESET = "\x1b[0m"
DIM = "\x1b[2m"
BLUE = "\x1b[34m"

def print_json(value: Any) -> None:
    print(json.dumps(value, indent=2, ensure_ascii=False))
    sys.exit(0)


def format_table(headers: Sequence[str], rows: Sequence[Sequence[str]]) -> list[str]:
    col_widths = [len(h) for h in headers]
    for row in rows:
        for i, cell in enumerate(row):
            if i < len(col_widths):
                col_widths[i] = max(col_widths[i], len(cell))
            else:
                col_widths.append(len(cell))

    lines: list[str] = []
    lines.append("  ".join(f"{h:<{col_widths[i]}}" for i, h in enumerate(headers)))
    lines.append("──".join("─" * w for w in col_widths))
    for row in rows:
        lines.append("  ".join(f"{cell:<{col_widths[i]}}" for i, cell in enumerate(row)))
    return lines


def print_table(headers: Sequence[str], rows: Sequence[Sequence[str]]) -> None:
    for line in format_table(headers, rows):
        print(line)


def die(message: str, code: int | None = None) -> NoReturn:
    """Print an error to stderr and exit with the given code (default 1)."""
    print(f"{RED}error:{RESET} {message}", file=sys.stderr)
    sys.exit(code if code is not None else 1)


def success(message: str) -> None:
    """Print a success message with a green checkmark to stdout."""
    print(f"{GREEN}✓{RESET} {message}")


def warn(message: str) -> None:
    """Print a warning with a yellow sign to stderr."""
    print(f"{YELLOW}⚠{RESET} {message}", file=sys.stderr)
