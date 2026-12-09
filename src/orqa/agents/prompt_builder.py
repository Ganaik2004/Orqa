from dataclasses import dataclass
from pathlib import Path

from orqa.git_utils.worktree_service import worktree_path
from orqa.types import Project, Session, Worktree

SKILL_ASSET = Path(__file__).parent / "assets" / "agent-system-prompt.md"

def load_skill_md()-> str:
    return SKILL_ASSET.read_text(encoding="utf-8")

@dataclass
class BuiltPrompt:
    system_prompt : str
    task_prompt : str | None


def build_prompt(* , project : Project , worktree : Worktree , 
                 mode_context : str | None , user_prompt : str | None , sibling_sessions : list[Session] | None = None,)-> BuiltPrompt:
    l1 = load_skill_md()
    wt_path = worktree_path(project.id , worktree.id)

    lines : list[str] = [
        "" , 
        "## Context" , 
        f"**Your working directory (worktree): ** {wt_path}" , 
         "> This is where you must read and write all files. Do NOT work in the project base directory.",
            "",
            f"**Project:** {project.id}",
            f"**Project base directory:** {project.path} — for reference only; do not edit files here",
            f"**Default branch:** {project.default_branch or 'main'}",
            f"**Worktree:** {worktree.id}",
            f"**Branch:** {worktree.branch}"

    ]
    if worktree.base_branch:
        base = f"**Base branch:** {worktree.base_branch}"
        if worktree.base_sha:
            base += f" @ {worktree.base_sha}"

        lines.append(base)

    if sibling_sessions:
        lines.append("")
        lines.append("**Sibling sessions in this worktree:**")
        for s in sibling_sessions:
            kind = "main" if s.is_main else s.type.value
            lines.append(f"- {s.id} ({kind}, type={s.type.value},state={s.state.value})")

    if mode_context:
        lines.append("")
        lines.append("## Mode Instructions")
        lines.append("")
        lines.append(mode_context)

    l2 = "\n".join(lines)
    l3 = read_project_rules(project.path)

    system_prompt = f"{l1}\n{l2}"
    if l3 :
        system_prompt += f"\n{l3}"

    return BuiltPrompt(
        system_prompt=system_prompt,
        task_prompt=user_prompt or None
    )


def read_project_rules(project_path : str) -> str | None:
    candidates = [
        Path(project_path) / "AGENTS.md",
        Path(project_path) / ".orqa" / "rules.md"
    ]

    for candidate in candidates:
        try:
            return candidate.read_text(encoding = "utf-8")
        except OSError:
            continue

    return None



