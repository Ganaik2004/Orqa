# PLAN.md — vibe-station → orqa (Python CLI-only rebuild)

> **This revision** corrects and enriches the prior PLAN.md against the actual `vibe-station` source, read from the local clone at `../vibe-station` (commit `f31a266`). Everything tagged `[VERIFIED: <file>]` was read directly from that clone. Deliberate deviations from the original are recorded in **§12**.
>
> Rename: `vst` → `orqa` (CLI name, data dir `~/.orqa`, env `ORQA_*`, tmux prefix `orqa-*`, paste buffer `_orqa_send-*`).

---

## 0. Source verification

- **Original**: https://github.com/fastestdevalive/vibe-station · commit `f31a266` · local clone `../vibe-station`.
- **Read in full** (this pass): `rust/vst-store/src/{schema,migration,row_mappers}.rs`, `rust/vst-git/src/{session_id,naming,slugify,prefix,branch_validator,worktree_service,paths}.rs`, `rust/vst-agents/src/{plugin,claude,registry,session_runtime,prompt_builder,context}.rs`, `rust/vst-proc/src/tmux.rs`, `rust/vst-lifecycle/src/lifecycle.rs`, `rust/vst-types/src/domain.rs`, `rust/vst-routes/src/{projects,modes}.rs` (partial), `rust/vst-cli/src/commands/{project/add,project/create,worktree/create}.rs`, `docs/API-CONTRACT.md`.
- **Key constants confirmed**: `MAX_MODES = 20` · `MAX_CONTEXT_LEN = 10_000` · `MAX_MODEL_LEN = 100` · lifecycle `POLL_INTERVAL_MS = 1_000`, `IDLE_THRESHOLD_MS = 4_000`, `CAPTURE_LINES = 20` · claude `ReadySignal { sentinel: "> ", fallback_ms: 15_000 }` · `MAX_SCRUB_LEN = 4000` · branch `MAX_LEN = 200`.

---

## 1. Parity definition (revised scope)

Same project: the same `vst` CLI commands (minus UI-integration ones), the same daemon (REST + auth + port picking + config.json), the same agent runtime (tmux Terminal channel + ACP Rich Chat channel), the same SQLite state, the same installer + single-binary packaging — on Linux/macOS (WSL on Windows).

### 1.1 Feature Inventory (CLI scope)

| ID | Feature | Where (original) | Ess/Nice | Diff | Evidence |
|----|---------|-------------------|----------|------|----------|
| F01 | Project registry: `add`/`create`/`rm`/`ls`/`info`; `id = slugify(name)`; prefix from `generate_project_prefix` (1–6 chars) + `make_unique_prefix`; duplicate by path/id/prefix | `vst-cli`, `vst-routes/src/projects.rs`, `vst-git/src/{slugify,prefix}.rs` | Essential | Beginner | VERIFIED |
| F02 | Data dir `~/.orqa/`: config.json (0600), `.orqa.db`, modes.json, logs, `projects/<id>/{session-data,worktrees}` | README.md, `vst-git/src/paths.rs` | Essential | Beginner | VERIFIED |
| F03 | Worktrees: `create`/`rm`/`rename`/`done`/`ls`/`info`; sort order | `vst-cli`, `vst-git/src/worktree_service.rs` | Essential | Beginner | VERIFIED |
| F04 | Worktree ID `<prefix>-<n>` (`vs-12`), monotonic, never reused | `session_id.rs`, `schema.rs` | Essential | Beginner | VERIFIED |
| F05 | Branch naming: `slugify_prompt` + git-safe validation; `--base`; `baseBranch`/`baseSha`; `--branch` is **optional** (derived) | `naming.rs`, `branch_validator.rs`, `worktree_service.rs` | Essential | Intermediate | VERIFIED |
| F06 | Sessions: `agent`\|`terminal`; `isMain` bool (no `slot` column); default names `"Agent {n}"`/`"Terminal {n}"`; main-slot guard | `domain.rs`, `sessions.rs`, `schema.rs` | Essential | Beginner | VERIFIED |
| F07 | tmux runtime: `new-session -d`, ready signal (sentinel/fallback), `send-keys`, paste buffer `_orqa_send-<sid>`, `capture-pane -p -e -S` | `vst-proc/src/tmux.rs` | Essential | Intermediate | VERIFIED |
| F08 | Terminal sessions: `create`/`ls`/`info`/`rename`/`terminate`/`attach`/`output` | `vst-cli` | Essential | Beginner | VERIFIED |
| F09 | `agent send` (`--file`/`--attach`/`--queue`/`--wait`/`--timeout`), `agent output --lines`, `agent transcript` | API-CONTRACT.md | Essential | Beginner | VERIFIED |
| F10 | Lifecycle poller (1 s): `not_started`/`working`/`idle`/`waiting_for_human`/`done`/`exited` (UI `drafting` dropped) | `vst-lifecycle/src/lifecycle.rs` | Essential | Intermediate | VERIFIED |
| F11 | PR poller (30 s) + pr `none`/`draft`/`open`/`merged`/`closed` on isMain session, branch guard | `vst-lifecycle/src/{pr_poller,github}.rs` | Essential | Intermediate | VERIFIED |
| F12 | Modes: `add`/`rm`/`ls`; name+cli+context; cli immutable; **max 20**; stored in `modes.json` | `vst-routes/src/modes.rs` | Essential | Beginner | VERIFIED |
| F13 | Prompt layers L1/L2/L3 with `<project>/AGENTS.md` or `.vibe-station/rules.md` read at spawn | `vst-agents/src/prompt_builder.rs` | Essential | Beginner | VERIFIED |
| F14 | Daemon: port 7421→7520, config.json, `.daemon.lock`, auto-start, boot recovery | README.md, ARCHITECTURE.md | Essential | Intermediate | VERIFIED |
| F15 | REST: `/health`, `/projects`, `/worktrees`, `/sessions` (+`resume`/`send`/`output`), `/modes`, `/supported-clis` | API-CONTRACT.md | Essential | Intermediate | VERIFIED |
| F16 | CLI = thin REST client; exit codes 0/1/2/3/4/5; `--json`; id as last stdout line; `ORQA_*` env; `completion` | API-CONTRACT.md | Essential | Beginner | VERIFIED |
| F17 | Auth (simplified): master token in-memory, cliToken persisted, Bearer on REST, `ORQA_CLI_TOKEN`, unauthorized exit 5 | AUTH.md (adapted) | Essential | Beginner | VERIFIED |
| F18 | Agent plugins: claude, cursor, opencode, agy (codex/pi optional) via one `AgentPlugin` protocol + registry | `vst-agents/src/{plugin,registry}.rs` | Essential | Intermediate | VERIFIED |
| F19 | Restore/resume per CLI + native chat-id capture | `vst-agents/src/{claude,native_chat_id}.rs` | Essential | Hard | VERIFIED |
| F20 | `agent reset` (supersededBy), `handoff` (handoffSummary), `stop`, `rename` | `sessions.rs`, `schema.rs` | Essential | Intermediate | VERIFIED |
| F21 | Subagents (own mode/model) + handoff + parent auto-wake on child waiting_for_human | `vst-lifecycle/src/subagent_notify.rs` | Essential | Hard | VERIFIED |
| F22 | Rich Chat (json channel): ACP JSON-RPC client, normalize → events, transcript, meta | `vst-agents/src/{acp_connection,acp_transport,normalize,json_agent_session}.rs` | Essential | Hard | VERIFIED |
| F23 | Chat control: steer-or-queue, stop, queue cancel, `--attach`, mid-turn steering | `sessions.rs` | Essential | Hard | VERIFIED |
| F24 | Channel toggle json↔tmux + native history import | `vst-lifecycle/src/channel.rs` | Essential | Hard | VERIFIED |
| F25 | `doctor` (tmux, git, agent CLIs, daemon) | `vst-daemon/src/doctor.rs` | Essential | Beginner | VERIFIED |
| F26 | Installer: curl\|sh, no sudo, `~/.local/bin`, re-runnable | README.md, scripts/install.sh | Essential | Intermediate | VERIFIED |
| F27 | skill/ folder: SKILL.md | skill/SKILL.md | Essential | Beginner | VERIFIED |
| F28 | Single binary: CLI + daemon (PyInstaller) + bundled ACP adapters | ARCHITECTURE.md (adapted) | Essential | Intermediate | VERIFIED |

### 1.2 Explicitly dropped (unchanged from prior plan)

Web UI, WebSocket `/ws`, desktop app, PWA/mobile/QR/tunnel/`allowNetworkAccess`, `vst open`/`files`/`file`, LSP symbol navigation, harness `/limits`, `/skills`/`/settings`, drafts (`global_drafts`, `drafting` state, `draftPrompt`/`draftConfig`/`modeIcon` columns), scheduled messages (REST-only), browser auth. Recorded in `docs/FULL-PARITY-BACKLOG.md` in P12.

---

## 2. Substitutions (unchanged, with one clarification)

- **Single binary → PyInstaller --onefile**.
- **ACP adapters are third-party executables** — bundle the same `claude-acp`/`codex-acp` executables; write the ACP **client** in Python (asyncio + NDJSON JSON-RPC). `agy` stays terminal-only (`supports_json() == false`).
- Library swaps: tmux via subprocess (identical argv), `rg --files` fallback, `fancy_regex` → Python `re` (identical for these patterns; `naming.rs`'s `\w` is ASCII-equivalent for the patterns used), double-fork+setsid.

---

## 3. Prerequisites (unchanged)

Linux or macOS (tmux required) / WSL2 on Windows. Python ≥ 3.11, git ≥ 2.5, tmux, one agent CLI. `bun` optional (claude-acp dev fallback).

---

## 4. Tech choices (unchanged)

`typer` · `FastAPI`+`uvicorn` · `httpx` · `sqlite3` (stdlib, WAL+FK) · `pydantic` · `pytest`+`pytest-asyncio` · `PyInstaller`.

---

## 5. Folder structure (final)

```
orqa/
├── pyproject.toml
├── src/orqa/
│   ├── __main__.py              # CLI entry (CLI; "daemon run" dispatch in P5)
│   ├── types.py                 # Project, Worktree, Session (+ enums)
│   ├── errors.py                # ExitCode, CliError, NotFoundError, ConflictError
│   ├── session_id.py            # P3  generate_session_id, tmux_name_for_session
│   ├── store/
│   │   ├── schema.py            # DDL + add_column_if_missing
│   │   └── store.py             # Store CRUD
│   ├── git_utils/
│   │   ├── repo.py              # is_git_repo, current_branch
│   │   ├── slugify.py           # slugify (project id)
│   │   ├── prefix.py            # P3-fix generate_project_prefix, make_unique_prefix
│   │   ├── naming.py            # slugify_prompt
│   │   ├── branch_validator.py  # validate_branch
│   │   └── worktree_service.py  # create/remove worktree
│   ├── proc/
│   │   └── tmux.py              # P3  Tmux wrapper (isolated -L socket)
│   ├── agents/
│   │   ├── plugin.py            # P3  AgentPlugin protocol + ReadySignal + PromptDelivery
│   │   ├── registry.py          # P3  resolve_plugin, binary detection
│   │   ├── claude.py            # P3  claude plugin
│   │   ├── prompt_builder.py    # P4  L1/L2/L3
│   │   ├── context.py           # P4  ResolvedContext + ORQA_* env
│   │   ├── session_service.py   # P3  spawn orchestration (agent/terminal/main)
│   │   └── ...                  # P7-P10 plugins/ACP
│   ├── cli/
│   │   ├── output.py
│   │   ├── project.py
│   │   ├── worktree.py
│   │   ├── agent.py             # P3
│   │   ├── terminal.py          # P3
│   │   ├── mode.py              # P4
│   │   └── ...
│   ├── client.py                # P5  httpx client, exit-code mapping, auto-start
│   └── daemon/
│       ├── app.py               # P5
│       ├── lifecycle.py         # P3  poll_once (tested directly; runs in P5)
│       └── routes/
├── skill/SKILL.md               # P11
├── scripts/                     # P11
└── tests/                       # per phase
```

---

## 6. Data model (SQLite, CLI scope) — CORRECTED

### 6.1 projects

Original `[VERIFIED: schema.rs]` — note it has **no `name` column**; `id` is the slug of the display name:

```sql
CREATE TABLE projects (
  id TEXT PRIMARY KEY,            -- slugify(display_name)
  absolutePath TEXT NOT NULL,
  prefix TEXT NOT NULL,           -- 1-6 char, generate_project_prefix(id) (+ make_unique_prefix)
  isGit INTEGER NOT NULL,
  defaultBranch TEXT,             -- NULL for non-git
  createdAt TEXT NOT NULL,
  hidden INTEGER NOT NULL DEFAULT 0,
  directSessionSeq INTEGER NOT NULL DEFAULT 0,   -- direct (no-worktree) session slots
  nextWorktreeNum INTEGER NOT NULL DEFAULT 1
);
```

**Our rebuild deviates (documented in §12)**: `id` = UUID string, plus a separate `name TEXT UNIQUE` column, and `prefix TEXT UNIQUE`. `defaultBranch` is `NOT NULL DEFAULT 'main'`. `lspEnabled` (UI-only) dropped.

### 6.2 worktrees `[VERIFIED: schema.rs]` — already faithful

```sql
CREATE TABLE worktrees (
  id TEXT PRIMARY KEY,           -- <prefix>-<n>
  projectId TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
  name TEXT,
  branch TEXT NOT NULL,
  baseBranch TEXT,
  baseSha TEXT,
  createdAt TEXT NOT NULL,
  pinnedAt TEXT,
  hiddenAt TEXT,
  sortOrder REAL NOT NULL,       -- now_ms()
  terminalSeq INTEGER NOT NULL DEFAULT 0,
  agentSeq INTEGER NOT NULL DEFAULT 0,
  branchIsPlaceholder INTEGER NOT NULL DEFAULT 0
);
```

### 6.3 sessions `[VERIFIED: schema.rs + migration.rs]` — CORRECTED

Base columns (ported exactly; `worktreeId` nullable for **direct** sessions; CHECKs enforced):

```sql
CREATE TABLE sessions (
  id TEXT PRIMARY KEY,                          -- <scopeId>-<a|t>-<8hex>
  worktreeId TEXT REFERENCES worktrees(id) ON DELETE CASCADE,   -- NULL for direct
  projectId TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
  isMain INTEGER NOT NULL DEFAULT 0 CHECK (isMain = 0 OR worktreeId IS NOT NULL),
  sortOrder REAL NOT NULL,                      -- now_ms()
  type TEXT NOT NULL CHECK (type IN ('agent','terminal')),
  modeId TEXT,
  name TEXT,
  nameSource TEXT CHECK (nameSource IN ('auto','user') OR nameSource IS NULL),
  tmuxName TEXT NOT NULL,
  useTmux INTEGER NOT NULL,
  channel TEXT,                                 -- 'tmux'|'pty'|'json', NULL for terminal
  state TEXT NOT NULL,                          -- not_started|working|idle|waiting_for_human|done|exited
  reason TEXT,
  lastTransitionAt TEXT NOT NULL,
  transcriptKind TEXT,
  transcriptPath TEXT,
  agentChatId TEXT,                             -- native chat id (P7)
  modelOverride TEXT,
  pinnedAt TEXT,
  initialPrompt TEXT,
  archivedAt TEXT,
  handoffSummary TEXT
);
```

Added later via `add_column_if_missing` (ALTER TABLE, matching `migration.rs`): `spawnedFrom` (P8, domain `parentSessionId`) · `supersededBy` (P7) · `prState`/`prNumber`/`prUrl`/`prCheckedAt`/`prBranch`/`prError`/`prErrorKind` (P8) · `acpSessionId` (P9). **Dropped** (UI-only): `draftPrompt`, `draftConfig`, `modeIcon`, `lspEnabled`, `openFiles`.

### 6.4 session id + tmux name `[VERIFIED: session_id.rs]`

```python
# orqa/session_id.py (port of vst-git/src/session_id.rs)
def generate_session_id(scope_id: str, kind: str) -> str:
    # scope_id = worktree id (worktree session) or project id (direct)
    # kind: 'a' (agent) | 't' (terminal); hex = secrets.token_hex(4)  ->  8 lowercase hex chars
    return f"{scope_id}-{kind}-{secrets.token_hex(4)}"

def tmux_name_for_session(session_id: str) -> str:
    return f"orqa-{session_id}"        # original: vst-<id>

# direct/pty/json (useTmux=False): tmux_name = f"__direct__-{session_id}"
```

### 6.5 slots / naming (no `slot` column) `[VERIFIED: sessions.rs]`

- `isMain` bool is the whole "m" concept. Main session (`isMain=True`) is auto-spawned by `worktree create`; `agent create` always makes `isMain=False` subagents.
- Default names (when no `--name` and no prompt slug): agent → `"Agent {agentSeq+1}"`, terminal → `"Terminal {terminalSeq+1}"`; counters stored back (monotonic). `nameSource`: explicit `--name` → `user`; prompt slug → `auto`; auto-numbered → `None`.
- `directSessionSeq` (project) sequences **direct** sessions, not the main session.

### 6.6 modes — NOT in SQLite `[VERIFIED: modes.rs]`

Stored in `~/.orqa/modes.json`. `MAX_MODES = 20` (README correct; API-CONTRACT's "max 10" is stale). Mode id = `mode-{ms}-{5hex}`. `cli` immutable post-create. `MAX_CONTEXT_LEN = 10_000`, `MAX_MODEL_LEN = 100`.

### 6.7 other tables

- `user_ordered_lists` — kept (sort order).
- `manifest_migrations` — **not needed** in orqa (we never had `manifest.json`; we go straight to SQLite). Do not create.
- Dropped (UI-only): `tunnel_state`, `global_drafts`, `scheduled_messages`, `openFiles`/`lspEnabled` columns.

Arrival: projects P1 · worktrees P2 · sessions P3 (+`spawnedFrom`/`supersededBy` P7/P8 · `pr*` P8 · `acpSessionId` P9). `agentChatId` column exists from P3 but is populated in P7.

---

## 7. Final CLI reference (CORRECTED)

`orqa project add|create|rm|ls|info` · `orqa worktree create|rm|rename|done|ls|info` · `orqa agent create|ls|info|rename|terminate|attach|output|transcript|send|stop|reset|restore|handoff` · `orqa terminal create|ls|info|rename|terminate|attach|output` · `orqa mode add|rm|ls` · `orqa status [--project] [--json]` · `orqa summary` · `orqa daemon start|stop|restart|status|run` · `orqa doctor` · `orqa --version|--help|completion`.

Key corrections:

- **`project add <path> [--name] [--prefix]`** — register an existing dir (git **or** non-git; `isGit` is detected, not required). `--name` defaults to dir basename; `id = slugify(name)`; prefix = `--prefix` (1–6 lowercase alnum) or `make_unique_prefix(generate_project_prefix(id))`. Conflict on duplicate path, id, or explicit prefix.
- **`project create <name> [--dir] [--start-agent --mode <id>] [--prompt] [--worktree]`** — a *separate* command: creates a new project (dir + optional `git init`) and optionally spawns a worktree/agent. Not an alias of `add`.
- **`worktree create <project-id> --mode <id> [--name] [--base] [--branch] [--prompt] [--prompt-file] [--channel tmux|json]`** — `--mode` required (P4 onward); `--branch` optional (derived from prompt); **auto-spawns the main session** atomically; prints worktree id last.
- **`agent create <worktree-id> [--mode] [--prompt] [--prompt-file] [--channel]`** — creates a **subagent** (`isMain=False`), not the main session.
- **`terminal create <worktree-id>`** — plain terminal (no mode/prompt/channel).
- **Session id = `<scope>-<a|t>-<8hex>`**; `info` shows slot (`m`/`a{n}`/`t{n}`) derived from `isMain` + counters, not stored.
- Conventions: `--json` single stdout value; exit codes 0/1/2/3/4/5; create-ids as last stdout line; `ORQA_*` env defaults (`ORQA_PROJECT`, `ORQA_WORKTREE`, `ORQA_SESSION`, `ORQA_DAEMON_URL`); destructive commands require explicit ids except `agent terminate` → `$ORQA_SESSION` (main-slot guard rejects `m`).

---

## 8. Phases (12)

Each phase lists its **faithful-port source** and verified specifics.

### Phase 1 — Foundations: project registry + CLI skeleton

- **Goal**: `orqa project add/rm/ls/info` against SQLite with tests.
- **Learn**: pyproject packaging, typer, sqlite3, pytest, the data dir.
- **Tasks**: scaffold; data dir init (`~/.orqa/`, config.json 0600, db); schema.py (projects + pragmas); types.py; `project add` (git **detection**, not rejection; `id`/`prefix`/uniqueness); `rm` (confirm); `ls`/`info` `--json`; exit-code + JSON helpers.
- **Faithful port**: `projects.rs::create_project`, `slugify.rs::slugify`, `prefix.rs::{generate_project_prefix,make_unique_prefix}`.
- **Files**: pyproject.toml, `src/orqa/{__main__,types}.py`, `store/{schema,store}.py`, `git_utils/{repo,slugify,prefix}.py`, `cli/{project,output}.py`, `tests/test_store.py`, `tests/test_project_cli.py`.
- **Manual**: `orqa project add /path --name my-app` → prints `my-app`; `orqa project ls --json` lists it.
- **Automated**: duplicate name → exit 3; unknown id → exit 2; non-git dir is **accepted** (`isGit=false`).
- **Done when**: add/rm/ls/info work per spec, tests green.
- **Mistakes**: rejecting non-git (original allows it); using `slugify` instead of `generate_project_prefix` for the prefix; skipping `make_unique_prefix`.
- **Budget**: 2–3 days. **Parity**: F01, F02(partial).

### Phase 2 — Worktrees + ID scheme

- **Goal**: `orqa worktree create/rm/rename/done/ls/info` with `<prefix>-<n>` ids and prompt-derived branches.
- **Faithful port**: `worktree_service.rs::{create_worktree_record,resolve_branch_for_create}`, `session_id.rs::reserve_next_worktree_num`, `naming.rs`, `branch_validator.rs`.
- **Tasks**: worktrees table + user_ordered_lists; `reserve_next_worktree_num` (seed from max + skip stray-dir/collision guard); `create` = `git worktree add <dir> -b <branch> [<base>]`, id `<prefix>-<n++>`; branch from prompt slug when `--branch` omitted; `rm`/`rename`/`done`/`ls`/`info`.
- **Files**: store worktrees, `git_utils/{worktree_service,naming,slugify,branch_validator}.py`, `cli/worktree.py`, `tests/test_worktrees.py`.
- **Manual**: `orqa worktree create my-app --prompt="Implement auth flow"` → prints `<prefix>-1` last.
- **Automated**: id non-reuse across rm; slugify unit tests; branch validation.
- **Done when**: lifecycle works, ids never reused.
- **Mistakes**: reusing ids; skipping `git worktree prune`; omitting the reserve collision guard.
- **Budget**: 2–3 days. **Parity**: F03, F04, F05.

### Phase 3 — tmux sessions, one agent (claude), send/output/attach, lifecycle

- **Goal**: `worktree create` starts claude in tmux; `send`/`output`/`attach` work; states update.
- **Learn**: tmux CLI, ready signals, pane capture, plugin pattern.
- **Faithful port**: `vst-proc/src/tmux.rs`, `session_id.rs::{generate_session_id,tmux_name_for_session}`, `plugin.rs::{AgentPlugin,ReadySignal,PromptDelivery}`, `claude.rs`, `registry.rs`, `lifecycle.rs`.
- **Tasks**:
  1. sessions table (§6.3) + `Session` type + store CRUD + slot counters.
  2. `proc/tmux.py` — argv-only subprocess; `-L <socket>` isolation; `new-session -d -s -c -e ... <argv>`; `has-session`; `kill-session`; `kill-server`; `list-sessions -F #{session_name}` (classify "no server running" → empty); `send-keys -t <t> <keys> [Enter]`; `capture-pane -p -t <t> [-e] [-S -<lines>]`; `paste_buffer` = write temp file → `load-buffer -b _orqa_send-<sid> <file>` → `paste-buffer -b _orqa_send-<sid> -d -p -t <t>`.
  3. Plugin protocol (`agents/plugin.py`) + registry + claude plugin: `get_launch_command() = ["claude"]`; env `CLAUDECODE=1`, `CLAUDE_CODE_ENTRYPOINT=cli`; `get_ready_signal() = ReadySignal(sentinel="> ", fallback_ms=15000)`; `prompt_delivery = Inline`; `compose_launch_prompt` → shell line `claude --dangerously-skip-permissions --chrome --system-prompt "$(cat <file>)" [--model X] <task>`.
  4. `session_service.py` + `worktree create` auto-spawns main session (`isMain=True`) + `agent create` (subagent) + `terminal create`; name/`nameSource` derivation; `state=not_started`, `lastTransitionAt=now`, `sortOrder=now_ms`.
  5. `agent send` (`--wait` default, `--timeout 60000`, `--queue`), `output --lines=100`, `attach`; ready-signal wait (poll capture-pane for sentinel / fallback).
  6. `daemon/lifecycle.py::poll_once` — one `list-sessions` snapshot/tick; skip `not_started`/`done`/`exited`/`drafting`/json/`useTmux=False`; SHA-1 of last 20 lines; `ever_worked=True` ⇒ idle-stable → `waiting_for_human`; hash change from `waiting_for_human` → `working`; pane-gone → `exited`.
- **Files**: `store/sessions` (in store.py), `session_id.py`, `proc/tmux.py`, `agents/{plugin,registry,claude,session_service}.py`, `daemon/lifecycle.py`, `cli/{agent,terminal,worktree}.py`, `tests/{test_sessions,test_tmux,test_agent_cli,test_lifecycle}.py`.
- **Manual**: `orqa worktree create app --mode coder --prompt "…"` → claude in `tmux ls` (name `orqa-<sid>`); `orqa agent send <sid> "Add a README" --wait` blocks then prints reply; `orqa agent attach` drops you in.
- **Automated**: fake claude shim (prints `"> "`, echoes stdin) — assert spawn env, ready detection, paste-buffer send, capture; state transitions; `test_tmux.py` uses an isolated `tmux -L <socket>`.
- **Done when**: create/send/output/attach end-to-end with one agent.
- **Mistakes**: shell-quoting prompts (argv only); killing the tmux server instead of the session; treating `agent create` as the main-session creator.
- **Budget**: 3–4 days. **Parity**: F06, F07, F08, F09, F10.

### Phase 4 — Modes + AGENTS.md rules + status/summary

- **Goal**: modes with CLI+context, L1/L2/L3 prompts, `status`/`summary`.
- **Faithful port**: `modes.rs` (`MAX_MODES=20`, `modes.json`, `mode-{ms}-{5hex}` ids, cli immutable), `prompt_builder.rs`, `context.rs`.
- **Tasks**: `modes.json` store (add/rm/ls, duplicate-name conflict, max 20, `--preset`); mode wiring; `prompt_builder` L1 (embedded base instructions) + L2 (project/worktree/baseBranch@baseSha/sibling sessions/mode context) + L3 (`AGENTS.md` or `.vibe-station/rules.md` at spawn); `context.py` `ORQA_*` env (`ORQA_SESSION`, `ORQA_SPAWN_TOKEN`, `ORQA_WORKTREE`, `ORQA_PROJECT`, `ORQA_DATA_DIR`, `ORQA_DAEMON_URL` when port>0, `PATH`); status/summary.
- **Files**: `store/modes.py`, `agents/{prompt_builder,context}.py`, `cli/{mode,status,summary}.py`, `tests/{test_modes,test_prompt_builder}.py`.
- **Manual**: `orqa mode add --name Coder --cli claude --context "You write Go."`; create agent with it; system prompt contains L1+L2+L3 with your AGENTS.md line.
- **Automated**: rules fallback order; duplicate-mode rejection; 20-mode cap; layer order.
- **Done when**: mode-driven agents get correct prompts.
- **Mistakes**: caching rules at startup instead of spawn; modes in SQLite (original uses modes.json); capping at 10 instead of 20.
- **Budget**: 2 days. **Parity**: F12, F13, F16(status/summary).

### Phase 5 — Daemon + REST core; CLI becomes a thin client

- **Goal**: `orqa daemon run` serves FastAPI on 7421 (or next free ≤7520); every command goes over HTTP.
- **Faithful port**: API-CONTRACT.md routes; `client.rs` exit-code mapping.
- **Tasks**: `app.py` (flock `.daemon.lock`, port 7421..7520, config.json 0600, boot recovery reconciling db vs live tmux); routes `/health` `/projects` `/worktrees` `/sessions`(+`send`/`output`/`resume`) `/modes` `/supported-clis`; move session logic server-side; `client.py` with exit-code mapping + auto-start; `daemon status/stop/restart/run`; `completion`; `ORQA_*` env defaults.
- **Files**: `daemon/{app,routes/*}.py`, `cli/{client,daemon}.py`, `tests/test_api.py` (httpx ASGITransport).
- **Manual**: `orqa daemon status` → port; `curl :7421/health` → `{ok,version,port,uptime}`.
- **Automated**: port fallback; id-as-last-line; exit 4 when daemon down.
- **Done when**: all P1–P4 commands work through the daemon.
- **Mistakes**: CLI writing state directly; forgetting boot recovery; off-by-one port range.
- **Budget**: 3 days. **Parity**: F14, F15, F16.

### Phase 6 — Auth (CLI-scope)

- **Goal**: master token in-memory, cliToken persisted, Bearer enforced.
- **Tasks**: mint master token at boot (never on disk); derive + persist cliToken in config.json; Bearer on all REST except `/health`; `ORQA_CLI_TOKEN` override; unauthorized → exit 5; token rotation on restart (cookies/origin dropped — no browser).
- **Files**: `daemon/auth.py`, cli client auth, `tests/test_auth.py`.
- **Manual**: remove cliToken → commands exit 5; `ORQA_CLI_TOKEN=wrong orqa project ls` → 401.
- **Automated**: route exemptions; rotation invalidates old cliToken; config.json mode 0600.
- **Done when**: every route authenticates, CLI auto-picks up tokens.
- **Budget**: 1–2 days. **Parity**: F17.

### Phase 7 — Multi-agent plugins, restore/resume, reset

- **Goal**: claude + cursor + opencode + agy plugins; `agent restore`; `agent reset/stop`.
- **Faithful port**: `plugin.rs` full trait, `cursor.rs`, `opencode.rs`, `agy.rs`, `claude.rs::{get_restore_command,capture_chat_id}`, `native_chat_id.rs`.
- **Tasks**: cursor/opencode/agy plugins (+codex/pi optional); `ORQA_*` env on spawn; native chat-id capture per CLI (claude `SessionStart` hook file `.vibe-station/agent-chat-ids/<sessionId>`, cursor create-chat, opencode hook poll, agy log poll); `agent restore`; `agent reset` (`supersededBy`, `isMain:false`); `agent stop`; main-slot guard + promotion carrying pr.
- **Files**: `agents/{cursor,opencode,agy,codex,pi,native_chat_id}.py`, `routes/sessions.py`, `tests/{test_plugins,test_restore}.py`.
- **Automated**: fake CLIs emitting hook files; restore gating on empty conversations (`get_restore_command → None` when no stored id + no conversation); reset visibility.
- **Done when**: 4 agents run/restore/reset correctly.
- **Mistakes**: resuming empty conversations; keying chat-id files by cwd instead of session id.
- **Budget**: 3–4 days. **Parity**: F18, F19, F20.

### Phase 8 — Subagents, handoff, PR poller

- **Goal**: agents create subagents and hand work over; PR states surface in `status --json`.
- **Faithful port**: `subagent_notify.rs`, `handoff.rs`, `pr_poller.rs`, `github.rs`.
- **Tasks**: subagent flow (agent runs `orqa agent create` via env defaults; child inherits parent channel when modes share CLI); parent auto-wake on child `waiting_for_human`; `agent handoff`; pr poller 30 s writing only to isMain (`prState`/`number`/`url`/`branch` + branch guard; `gh` CLI or git remote).
- **Files**: `daemon/{subagents,pr}.py`, `agents/handoff.py`, `tests/{test_subagents,test_pr}.py`.
- **Budget**: 3 days. **Parity**: F21, F11.

### Phase 9 — Rich Chat over ACP (core)

- **Goal**: the `json` channel: structured turns for claude/cursor/opencode, transcript, `agent send` steering.
- **Faithful port**: `acp_connection.rs`, `acp_transport.rs`, `normalize.rs`, `json_agent_session/*`, `claude.rs::{claude_acp_spec,run_turn,acp_meta,acp_model_env}`.
- **Tasks**: `acp_client.py` (spawn adapter/native ACP binary, `initialize`, `session new/load/prompt/cancel`, idle-TTL disposal, one connection per session); `normalize.py` → NormalizedEvent; `POST /chat` (202 steer-or-queue); transcript (404 on tmux); meta rebuild from transcript tail; `agent transcript --json`; `agent send` on json channel.
- **Files**: `agents/{acp_client,normalize,json_session}.py`, `routes/chat.py`, `tests/test_acp.py` (fake ACP server over stdio).
- **Done when**: claude Rich Chat works end-to-end from the CLI.
- **Mistakes**: spawning a process per turn; treating the ACP session id as the native chat id (they're separate: `acpSessionId` vs `agentChatId`).
- **Budget**: 5–6 days (hardest). **Parity**: F22, F09(transcript).

### Phase 10 — Rich Chat control: steering, stop, toggle, history import

- **Goal**: full chat-control semantics.
- **Faithful port**: `sessions.rs` chat routes, `channel.rs`, `native_history_importer.rs`.
- **Tasks**: steer gates (`supports_mid_turn_steering` — claude only); `agent send --queue` vs steer; stop[/:turnId]; queue cancel; `--attach` (400 on tmux targets); channel toggle json↔tmux with idle gate + native history import.
- **Files**: `routes/{chat,attachments}.py`, `agents/{history_import,steering}.py`, `tests/{test_chat_control,test_toggle}.py`.
- **Budget**: 3–4 days. **Parity**: F23, F24.

### Phase 11 — Doctor, skill folder, installer, single binary

- **Goal**: `orqa doctor`, published SKILL.md, curl installer, one-binary distribution.
- **Faithful port**: `vst-daemon/src/doctor.rs`, `scripts/install.sh`, `skill/SKILL.md`.
- **Tasks**: doctor (tmux/git/agent CLIs/daemon); skill/SKILL.md; install.sh; build.py → PyInstaller --onefile (CLI+daemon, no UI) with ACP adapter sidecars.
- **Budget**: 3 days. **Parity**: F25, F26, F27, F28.

### Phase 12 — Parity audit (LAST)

- **Goal**: row-by-row verification of the 28-row inventory; fix every gap; write `docs/FULL-PARITY-BACKLOG.md`.
- **Tasks**: scripted checklist (exit codes, JSON shapes, last-line ids); curl every REST route incl. 400/404/409/422; auth enforcement; state machine; ACP turn lifecycle + steering + transcript 404; side-by-side with running original if available.
- **Files**: `docs/PARITY-AUDIT.md`, `docs/FULL-PARITY-BACKLOG.md`, `tests/test_parity_contract.py`.
- **Budget**: 3–4 days. **Parity**: all rows.

---

## 9. Parity tracker (unchanged mapping)

| Feature | P1 | P2 | P3 | P4 | P5 | P6 | P7 | P8 | P9 | P10 | P11 | P12 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| F01 projects | ✅ | | | | | | | | | | | ♻ |
| F02 data dir | ◑ | | | | ◑ | | | | | | | ♻ |
| F03 worktrees | | ✅ | | | | | | | | | | ♻ |
| F04 id scheme | | ✅ | | | | | | | | | | ♻ |
| F05 branch slugify | | ✅ | | | | | | | | | | ♻ |
| F06 slots/main | | | ✅ | | | | | | | | | ♻ |
| F07 tmux runtime | | | ✅ | | | | | | | | | ♻ |
| F08 terminal sessions | | | ✅ | | | | | | | | | ♻ |
| F09 send/output/transcript | | | ✅ | | | | | | ✅ | | | ♻ |
| F10 lifecycle poller | | | ✅ | | | | | | | | | ♻ |
| F11 PR poller | | | | | | | | ✅ | | | | ♻ |
| F12 modes | | | | ✅ | | | | | | | | ♻ |
| F13 prompt layers | | | | ✅ | | | | | | | | ♻ |
| F14 daemon bootstrap | | | | | ✅ | | | | | | | ♻ |
| F15 REST core | | | | | ✅ | | | | | | | ♻ |
| F16 thin CLI/exit codes | | | | ◑ | ✅ | | | | | | | ♻ |
| F17 auth | | | | | | ✅ | | | | | | ♻ |
| F18 plugins | | | | | | | ✅ | | | | | ♻ |
| F19 restore/chat-ids | | | | | | | ✅ | | | | | ♻ |
| F20 reset/stop/rename | | | | | | | ✅ | | | | | ♻ |
| F21 subagents/handoff | | | | | | | | ✅ | | | | ♻ |
| F22 ACP core | | | | | | | | | ✅ | | | ♻ |
| F23 chat control | | | | | | | | | | ✅ | | ♻ |
| F24 channel toggle/import | | | | | | | | | | ✅ | | ♻ |
| F25 doctor | | | | | | | | | | | ✅ | ♻ |
| F26 installer | | | | | | | | | | | ✅ | ♻ |
| F27 skill folder | | | | | | | | | | | ✅ | ♻ |
| F28 single binary | | | | | | | | | | | ✅ | ♻ |

---

## 10. Mapping table (unchanged, with rename)

| Original | Rebuilt as | Behavior |
|----------|-----------|----------|
| vst-cli (Rust) | src/orqa/cli/ (typer) | identical |
| vst-daemon (axum) | src/orqa/daemon/ (FastAPI) | identical |
| vst-routes | src/orqa/daemon/routes/ | identical (CLI-consumed subset) |
| vst-ws | dropped | removed |
| vst-store (rusqlite) | src/orqa/store/ (sqlite3) | identical schema (minus UI tables) |
| vst-types | src/orqa/types.py (pydantic) | identical (flat camelCase; `lifecycle` flattened) |
| vst-lifecycle | daemon/lifecycle.py + pr.py | identical |
| vst-agents (6 plugins) | src/orqa/agents/ (protocol classes) | identical |
| vst-git | src/orqa/git_utils/ + session_id.py + prefix.py | identical |
| vst-proc | src/orqa/proc/ | identical |
| merged binary | PyInstaller --onefile | substituted |
| scripts/install.sh | scripts/install.sh + build.py | identical |
| skill/SKILL.md | skill/SKILL.md (adapted) | adapted |

---

## 11. Risks and open questions (RESOLVED where verified)

1. **ACP Rich Chat (P9/P10) hardest** — unchanged. Fake-ACP-server tests from day one; claude first.
2. **Doc drift — resolved by source**: modes **max 20** (`MAX_MODES=20`, README correct); `--branch` is **optional** (derived; API-CONTRACT's "required" is stale); channel is `tmux|pty|json`.
3. **Resolved**: exact tmux session naming = `vst-<sessionId>` (→ `orqa-<sessionId>`); session id format = `<scope>-<a|t|-<8hex>`; handoff bytes still [ASSUMPTION].
4. **Windows** — WSL2 only.
5. **Scope discipline** — unchanged (backlog in P12).

---

## 12. Known deviations (deliberate)

1. **Project `id` is a UUID** (your convention) — original is `id = slugify(name)` with no `name` column. We add `name TEXT UNIQUE`. Paths therefore use UUIDs (`~/.orqa/projects/<uuid>/…`), losing the original's greppable slug paths.
2. **`git init` / `project create`** is a separate command in the original (new dir + git-init + optional agent). Our Phase 1 aliased `add`/`create`; correct to split.
3. **Git validation** — original **allows** non-git projects (`isGit=false`); our Phase 1 currently **rejects** them. Fix to match the source (worktrees then reject non-git with a `NOT_GIT` error).
4. **Timestamp format** — original emits `…T12:34:56.000Z` (ms + `Z`); ours emits `…T12:34:56.789012+00:00`. Fix `_now_iso()` to `.000Z`.
5. **Prefix derivation** — must be `generate_project_prefix(id)` + `make_unique_prefix` (1–6 chars), not `slugify(name)`. Fix (this drives every worktree/session id).
6. **Dropped UI-only columns/tables**: `lspEnabled`, `openFiles`, `draftPrompt`, `draftConfig`, `modeIcon`, `tunnel_state`, `global_drafts`, `scheduled_messages`, `manifest_migrations` (no legacy manifest).
7. **`manifest_migrations`** not created — orqa has no `manifest.json` → SQLite boot migration.
8. **`lifecycle` flattened** — original nests `{state, reason, lastTransitionAt}` in the domain record; we keep them as flat columns (matches our Project/Worktree style + DB).
