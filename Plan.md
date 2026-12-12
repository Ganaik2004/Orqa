# PLAN.md — orqa: build a vibe-station-class product while learning how real products are made

> **Read order for the coding agent:** `AGENTS.md` → `AGENT-GUIDE.md` → this file → `PROGRESS.md` → the phase file the learner asked for.
> **Start a phase by saying:** `coding P5` (or `coding P5.3` for a specific step).

---

## 1. What this project is

`orqa` is a Python rebuild of **vibe-station** (original at `../vibe-station`, read-only): a local tool that runs several AI coding agents in parallel, each in its own git worktree and tmux session, controlled from **two clients**:

- a **CLI** (`orqa …`), and
- a **web client** (React app in the browser, served by the daemon).

No desktop app. Linux / macOS (WSL2 on Windows).

## 2. The learner and the real goal

A complete beginner. The product is the *vehicle*; the **real deliverable is understanding**: system design, solution architecture, code flow, and the reasons behind every function. Every phase therefore starts with a **design session** and ends with a **teach-back**. The agent teaches in chat and the learner **types every line** into the repo (see `AGENT-GUIDE.md`).

Time budget: 3 h on weekdays, 6 h on weekend days.

## 3. Target architecture

```
        ┌────────────┐        ┌──────────────────────────┐
        │  CLI       │──REST──▶                          │
        │ (typer)    │        │        DAEMON            │──▶ SQLite  (~/.orqa/.orqa.db)
        └────────────┘        │  FastAPI + uvicorn       │──▶ modes.json, config.json
                              │                          │
        ┌────────────┐  REST  │  routes (thin)           │──▶ git  (worktrees)
        │ Web client │◀──────▶│  services (the logic)    │
        │ React/Vite │        │  auth + origin policy    │──▶ tmux  (one session per agent)
        │ xterm.js   │◀──WS──▶│  WebSocket hub           │        └─ claude / cursor / opencode / agy
        └────────────┘ events │  background pollers:     │
                       bytes  │   • lifecycle (1 s)      │──▶ ACP adapters (Rich Chat, stdio JSON-RPC)
                              │   • PR status (30 s)     │──▶ gh CLI (PR status)
                              │   • scheduled messages   │
                              └──────────────────────────┘
```

Key rules (they appear again and again in the phases):
1. **Only the daemon writes state.** CLI and web are clients.
2. **Routes are thin**, services hold logic, the store owns SQL.
3. **One source of truth per fact** (server: DB for records, tmux for "is it alive"; web: one store).
4. **Push on change only**; clients fetch first, then follow events.
5. **Every external call is bounded** (timeout, backoff, visible "unknown" state).
6. **Security by default**: token on every call, origin checks, files served sandboxed.

## 4. Tech stack

Backend: Python ≥ 3.11 · `typer` · `FastAPI` + `uvicorn` · `httpx` · `sqlite3` (WAL, FK on) · `pydantic` · `pytest` (+ `pytest-asyncio`) · PyInstaller.
Web: Node ≥ 20 · `pnpm` · React 19 · Vite · TypeScript (strict) · `zustand` · `react-router` · `@xterm/xterm` · `react-markdown`/`remark-gfm` · `shiki` or `highlight.js` · `@dnd-kit` · `vitest` + Testing Library · Playwright.
System: git ≥ 2.5, tmux, at least one agent CLI (claude recommended). Optional: `gh`, `rg`.

## 5. Phase map

Status: **P1–P3 are already built** (CLI-only, direct to SQLite). P0 is new and teaches the fundamentals while recapping that code.

| Phase | Title | Steps | What exists at the end |
|---|---|---|---|
| P0 | Foundations + recap of P1–3 + fix-ups | 12 | You understand your own code; §12 gaps fixed |
| P1 | Project registry + CLI skeleton | done | `orqa project …` |
| P2 | Worktrees + ID scheme | done | `orqa worktree …` |
| P3 | tmux sessions, one agent, send/output/attach | done | claude in tmux, send/output/attach |
| P4 | Modes, prompt layers, lifecycle poller, integration drill, status/summary | 14 | agents get layered prompts; states update; end-to-end drill |
| P5 | Daemon + REST; thin CLI | 14 | everything runs through the daemon |
| P6 | Auth + local-web security | 11 | tokens, signed cookie, origin policy |
| P7 | **Web I:** JS/TS/React, read-only dashboard | 14 | browser login + live-less sidebar |
| P8 | Realtime WebSocket | 12 | live updates in every tab |
| P9 | **Web terminal** (xterm.js ↔ tmux) | 13 | agents in the browser |
| P10 | **Web II:** actions, modes, settings, doctor, onboarding, e2e | 13 | browser-only workflow |
| P11 | Multi-agent plugins, restore, reset | 13 | 4 CLIs, resumable |
| P12 | Subagents, handoff, PR status | 12 | agents orchestrate agents |
| P13 | Rich Chat I: ACP backend | 14 | structured chat engine |
| P14 | Rich Chat II: control | 12 | steer / queue / stop / attach / toggle |
| P15 | **Web III:** chat UI | 14 | full chat in the browser |
| P16 | Files, preview, diffs, skills, drafts, scheduling | 14 | comfort features |
| P17 | Hardening, packaging, installer, capstone | 14 | one binary + installer; you present it |
| P18 | Stretch menu (optional) | 7 items | limits, LSP, remote access, … |

Total core: **196 steps** at ~90–120 min each ≈ 320 h ≈ **16–20 weeks** at your schedule (including time for debugging and revision). Hard phases: P7 (new world), P13 (protocols/concurrency) — they may take 1.5–2 weeks.

**Milestones you can show people:** after P5 *(daemon)* · after P9 *(agents in your browser)* · after P10 *(full browser workflow)* · after P15 *(rich chat)* · after P17 *(installable product)*.

## 6. Coverage: vibe-station feature → phase

| vibe-station feature | Phase |
|---|---|
| Projects, worktrees, ids, branch naming | P1–P2 (+ P0 fixes) |
| tmux sessions, send/output/attach | P3 |
| Modes, prompt layers, AGENTS.md rules, lifecycle poller, integration drill, `status`/`summary` | P4 |
| Daemon, REST, port/lock/config, boot recovery, thin CLI | P5 |
| Auth (token, cookie, origin/CSRF) | P6 |
| Web app shell, sidebar, routing | P7 |
| Realtime events | P8 |
| Terminal in browser | P9 |
| Dialogs, settings, doctor, onboarding, drag-sort | P10 |
| claude/cursor/opencode/agy, restore, reset | P11 |
| Subagents, handoff, PR poller | P12 |
| Rich Chat (ACP), transcript, meta | P13 |
| Steering, queue, stop, attachments, channel toggle, history import | P14 |
| Chat UI | P15 |
| Files, preview, VCS diff, search, skills, drafts, scheduled messages | P16 |
| Logging, migrations, CI, installer, single binary, `skill/SKILL.md` | P17 |
| Limits panel, LSP, remote/tunnel, codex/pi, docker sandbox, theming | P18 (optional) |
| Desktop app (Tauri) | **not planned** |

## 7. How legacy plan phases map to this plan

`reference/LEGACY-PLAN.md` is the previous CLI-only plan. **Scope and phase order in this file win.** The legacy file stays authoritative for: data model (§6), CLI reference (§7), verified constants (§0), the deviations list (§12).

| Legacy | New |
|---|---|
| P1–P4 | P1–P4 (same) + P0 fix-ups |
| P5 daemon, P6 auth | P5, P6 (auth extended for the browser) |
| — | **P7–P10 web client (new)** |
| P7 plugins | P11 |
| P8 subagents/PR | P12 |
| P9, P10 ACP | P13, P14 (+ P15 chat UI, new) |
| — | P16 extended features (new) |
| P11 doctor/installer/binary | doctor → P10.9; installer/binary → P17 |
| P12 parity audit | folded into P17.14 (lightweight) |

Differences from the original that stay on purpose: project `id` is a UUID with a separate unique `name`; no desktop app; no tunnel/phone in core; browser auth is simplified (see P6).

## 8. Repository layout (target)

```
orqa/
├── AGENTS.md  AGENT-GUIDE.md  PLAN.md  PROGRESS.md  GLOSSARY.md
├── phases/  templates/  reference/
├── docs/            # the learner's notebook: architecture.md, design/, adr/, IDEAS.md, SECURITY.md
├── pyproject.toml
├── src/orqa/        # types, errors, store/, git_utils/, proc/, agents/, cli/, client.py, daemon/ (+ routes/, streams/)
├── web/             # React + Vite + TS app (src/api, src/store, src/hooks, src/components, src/routes)
├── skill/SKILL.md   # P17
├── scripts/         # install, build, package
└── tests/  web/e2e/
```

## 9. Ground rules (the short version)

1. One phase = one branch `phase-<n>`; one step = one commit; tag `phase-<n>-done`.
2. Learner types all code. Agent edits only `PROGRESS.md` and `GLOSSARY.md`.
3. Design session first, teach-back last, in every phase.
4. Tests green before every new step.
5. New ideas → `docs/IDEAS.md`, not into the current phase.
6. The original source teaches the *design*; we never paste Rust.

## 10. How to begin

Put these files in the repo root (the old `PLAN.md` is already preserved as `reference/LEGACY-PLAN.md`; keep your existing code as is). In the coding agent, say:

> `coding P0`
