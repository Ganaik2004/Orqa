from collections.abc import Callable


class PrefixError(Exception):
    """Unable to allocate the unique prefix for a stem."""


def generate_project_prefix(project_id: str) -> str:
    """Generate a 1-6 char lowercase-alnum prefix from a project id."""
    stripped = "".join(c for c in project_id if c.isascii() and (c.isalnum() or c in "-_"))
    id_ = stripped if stripped.strip() else "proj"

    if len(id_) <= 4:
        prefix = id_
    else:
        uppercase = "".join(c for c in id_ if c.isascii() and c.isupper())
        if len(uppercase) > 1:
            prefix = uppercase
        elif "-" in id_ or "_" in id_:
            sep = "-" if "-" in id_ else "_"
            prefix = "".join(word[0] for word in id_.split(sep) if word)
        else:
            prefix = id_[:3]

    lower = "".join(c for c in prefix.lower() if c.isascii() and c.isalnum())
    if not lower:
        fallback = "".join(c for c in id_[:3].lower() if c.isascii() and c.isalnum())
        prefix = fallback if fallback else "pr"
    else:
        prefix = lower

    return prefix[:6]


def make_unique_prefix(base: str, is_taken: Callable[[str], bool]) -> str:
    """Disambiguate a base prefix by appending a numeric suffix (`tes` → `tes2`)."""
    if not is_taken(base):
        return base
    for n in range(2, 1000):
        suffix = str(n)
        stem_len = max(6 - len(suffix), 1)
        stem = base[:stem_len]
        candidate = f"{stem}{suffix}"
        if not is_taken(candidate):
            return candidate
    raise PrefixError(f"Unable to allocate a unique prefix for '{base}'")
