def slugify(name: str) -> str:
    """Convert a display name into a project-id slug."""
    lower = name.strip().lower()
    out: list[str] = []
    prev_hyphen = False
    for c in lower:
        if (c.isascii() and c.isalnum()) or c == ".":
            out.append(c)
            prev_hyphen = False
        else:
            if not prev_hyphen and out:
                out.append("-")
            prev_hyphen = True

    trimmed = "".join(out).strip("-.")
    sliced = trimmed[:64]
    return sliced if sliced else "project"


def is_safe_project_id(project_id: str) -> bool:
    """A project id builds filesystem paths, so it must be one safe segment."""
    return (
        bool(project_id)
        and project_id != "."
        and project_id != ".."
        and "/" not in project_id
        and "\\" not in project_id
    )
