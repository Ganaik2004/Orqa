import json
import secrets

from orqa.agents.registry import SUPPORTED_CLIS
from orqa.store.store import data_home
from orqa.timeutil import now_iso, now_ms
from orqa.types import Mode

MAX_MODES = 20
MAX_NAME_LEN = 64
MAX_CONTEXT_LEN = 10_000
MAX_MODEL_LEN = 100

STARTER_MODES = [
        {
            "name": "coding",
            "context": (
                "You are a focused coding agent. Read the task, explore the codebase, "
                "make the change, run the tests, and report what you did and why."
            ),
        },
        {
            "name": "planning",
            "context": (
                "You plan before you write code. Investigate first, produce a "
                "step-by-step plan with trade-offs, and do not change any files."
            ),
        },
        {
            "name": "review",
            "context": (
                "You review code only. Find bugs, security issues and unclear logic. "
                "Report findings with file paths and line numbers; do not edit  anything."
            ),
        },
    ]

def modes_file():
    return data_home() / "modes.json"

def generate_mode_id() -> str:
    rand_part = f"{secrets.randbelow(0x100000):05x}"
    return f"mode-{now_ms()}-{rand_part}"


def validate_mode(name : str , cli : str , context : str , model : str | None) -> None:
    if not ( 1 <= len(name) <= MAX_NAME_LEN ):
        raise ValueError(f"Mode name must be between 1 and {MAX_NAME_LEN} characters.")

    if cli not in SUPPORTED_CLIS:
        raise ValueError(f"Unknown CLI '{cli}'. Expected one of : {','.join(SUPPORTED_CLIS)}.")
    
    if not (1<= len(context) <= MAX_CONTEXT_LEN):
        raise ValueError(f"Mode context must be between 1 and {MAX_CONTEXT_LEN} characters.")

    if model is not None and len(model) > MAX_MODEL_LEN:
            raise ValueError(f"Model identifier must not exceed {MAX_MODEL_LEN} characters.")

def load_modes() -> list[Mode]:
    try :
        text = modes_file().read_text(encoding="utf-8")
        return [Mode.model_validate(item) for item in json.loads(text)]
    except (OSError , TypeError , ValueError):
        return []

def save_modes(modes : list[Mode]) -> None:
    modes_file().parent.mkdir(parents=True, exist_ok=True)
    payload = [m.to_wire() for m in modes]
    modes_file().write_text(json.dumps(payload, indent=2), encoding="utf-8")


def resolve_mode(text : str) -> Mode | None:
    modes = load_modes()
    for m in modes:
        if m.id == text:
            return m
    for m in modes: 
        if m.name == text:
            return m
    return None


def add_mode(*, name : str , cli : str , context : str , model : str | None  = None)-> Mode:
    name = name.strip()
    context = context.strip()
    if model is not None:
        model = model.strip() or None
    validate_mode(name , cli , context , model)

    modes = load_modes()

    if len(modes) >= MAX_MODES:
        raise ValueError(f"Maximum {MAX_MODES} modes allowed.")

    if any(m.name == name for m in modes):
        raise ValueError(f"A mode named '{name}' already exists.")


    mode = Mode(
        id=generate_mode_id(),
        name= name , 
        cli = cli , 
        context = context,
        created_at=now_iso(),
        model = model
    )

    modes.append(mode)
    save_modes(modes)
    return mode

def ensure_starter_modes() -> list[Mode]:
    modes = load_modes()
    created : list[Mode] = []
    for entry in STARTER_MODES:
        if any(m.name == entry["name"] for m in modes):
            continue
        if len(modes) >= MAX_MODES:
            break

        mode = add_mode(name = entry["name"] , cli = "command-code" , context=entry["context"])

        modes.append(mode)

        created.append(mode)
    return created


def remove_mode(mode_id : str)-> bool:
    modes = load_modes()
    remaining  = [m for m in modes if m.id != mode_id]
    if len(remaining) == len(modes):
        return False

    save_modes(remaining)

    return True

def edit_mode(*, mode_id: str, name: str, cli: str, context: str, model: str | None = None) -> Mode | None:
    name = name.strip()
    context = context.strip()
    if model is not None:
        model = model.strip() or None
    validate_mode(name, cli, context, model)

    modes = load_modes()
    for mode in modes:
        if mode.id == mode_id:
            if any(other.name == name and other.id != mode_id for other in modes):
                raise ValueError(f"A mode named '{name}' already exists.")
            mode.name = name
            mode.cli = cli
            mode.context = context
            mode.model = model
            save_modes(modes)
            return mode
    return None

def reset_mode(mode_id: str) -> Mode | None:
    modes = load_modes()
    for mode in modes:
        if mode.id == mode_id:
            starter = next((s for s in STARTER_MODES if s["name"] == mode.name), None)
            if starter is None:
                raise ValueError(f"Mode '{mode.name}' has no built-in default to reset to.")
            mode.context = starter["context"]
            mode.cli = "command-code"
            save_modes(modes)
            return mode
    return None

