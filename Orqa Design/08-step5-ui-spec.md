# ORQA — Complete Frontend / UI Build Specification (V1)

> **How to use this document:** This is a self-contained build spec. Give this single file to your web-dev tool/chat and say: "Build the Orqa V1 web app exactly per this spec." Everything needed is inside: context, design system, every page, every component, every state, data types, API contract, behavior rules, QA checklist, full feature coverage, and a **complete diagram pack (§13, D1–D25)**: architecture, component tree, navigation, all screen/state wireframes, state machines, sequence diagrams, ER diagram, and event-flow charts. Do not add features listed in §12 (Out of Scope).
>
> **Recommended build order:** App shell + design system → mock API layer (§8.4) → Dashboard → Projects → Project detail → Worktree workspace (chat first, then changes panel) → Settings → QA pass (§10).

---

## 1. Product Context (read first)

**Orqa** is a local-first orchestrator for parallel AI coding agents. V1 supports **Claude Code only**, driven over **ACP (Agent Client Protocol)**. A local daemon owns all state; the web UI is a thin client (REST + WebSocket).

**Core loop:** register a git project → create a worktree with a task prompt (isolated branch + folder + agent starts in one step) → watch all agents on one dashboard → chat with agents, approve their permission requests → review diffs → stage / commit / push — all from the browser.

**Hard architecture rules (do not violate):**
1. **NO terminal anywhere.** No xterm.js, no PTY, no tmux, no shell UI. Agents are ACP subprocesses; all interaction is structured Rich Chat.
2. **1 worktree = 1 agent session** in V1 (schema supports more later; UI must not offer multi-session).
3. **Agent conversation memory lives in the agent.** UI transcript is a display record (append-only event log). Resume happens via the daemon (`session/load`); the UI never feeds history back.
4. **Git data is queried live** (status/diff/commit via daemon → git). Never cache git state as source of truth; always refetch after mutations.
5. **Local-first:** daemon binds loopback; no login screen on the local machine (token bootstrap); no accounts, no cloud.
6. Everything must work with **live WebSocket updates** and survive **daemon restarts** (auto-reconnect + session restore UI).

**V1 scope:** 16 features, 105 user stories (full matrix in §11). Success criteria: run 2–3 agents in parallel, see who needs you, answer from browser, review + commit + push, conversations survive restart — without ever opening a terminal (except one-time CLI login done outside the app).

---

## 2. Tech Stack (recommended)

| Layer | Choice | Notes |
| --- | --- | --- |
| Framework | React 19 + TypeScript + Vite | SPA, client-side routing |
| Routing | React Router (or TanStack Router) | Routes in §4.2 |
| Styling | Tailwind CSS + CSS variables for themes | Dark/light via `data-theme` on `<html>` (§3) |
| Components | shadcn/ui (Radix primitives) | Button, Dialog, Dropdown, Tabs, Tooltip, Toast, Select, Skeleton |
| Server state | TanStack Query | REST caching, invalidation after mutations |
| Live state | Native WebSocket + small store (Zustand) | Event fan-out to query cache / chat store |
| Diff rendering | Custom unified-diff renderer or `react-diff-viewer-continued` | Line-level green/red; no full syntax highlighting in V1 |
| Icons | lucide-react | Consistent stroke icons |
| Forms | react-hook-form + zod | Validation rules per §5 |
| Mock mode | MSW (Mock Service Worker) + fixture WS simulator | Build/test UI before daemon exists (§8.4) |
| Tests | Vitest + Testing Library; Playwright for flows | QA checklist §10 as test plan |

**Do NOT install:** xterm, node-pty, monaco, markdown renderers, LSP clients, i18n libs, analytics. (Out of scope §12.)

---

## 3. Design System

### 3.1 Theme tokens (CSS variables, both themes required — US-104)

| Token | Dark (default) | Light |
| --- | --- | --- |
| `--bg` | `#09090b` | `#ffffff` |
| `--bg-panel` | `#18181b` | `#f4f4f5` |
| `--bg-elevated` | `#27272a` | `#ffffff` |
| `--border` | `#27272a` | `#e4e4e7` |
| `--text` | `#fafafa` | `#18181b` |
| `--text-muted` | `#a1a1aa` | `#71717a` |
| `--accent` | `#8b5cf6` (violet) | `#7c3aed` |
| `--accent-soft` | `#8b5cf620` | `#7c3aed15` |
| `--danger` | `#ef4444` | `#dc2626` |
| `--success` | `#22c55e` | `#16a34a` |
| `--warning` | `#f59e0b` | `#d97706` |
| `--info` | `#3b82f6` | `#2563eb` |

### 3.2 Status colors (USED CONSISTENTLY EVERYWHERE — pills, dots, borders, groups)

| Agent status | Color | Pill label |
| --- | --- | --- |
| `working` | `--info` blue | Working (pulsing dot) |
| `waiting_for_human` | `--warning` amber | Needs you |
| `idle` | `--text-muted` gray | Idle |
| `done` | `--success` green | Done |
| `exited` | `--danger` red | Exited |
| `not_started` | gray outline | Starting… |

Worktree status: `active` (accent dot) / `done` (green check).

### 3.3 Typography, spacing, shape

- UI font: `Inter, system-ui, sans-serif`. Code/diffs/paths/branches: `"JetBrains Mono", ui-monospace, monospace`.
- Scale: 12 (caption) / 13 (secondary) / 14 (body) / 16 (section title) / 20 (page title) / 24 (brand).
- 4px spacing grid. Radius: buttons 6px, inputs 8px, cards/modals 10px. Borders 1px `--border`; shadows only on modals/popovers.
- Density: compact developer-tool feel. Row height 32–36px in lists; chat line-height 1.6.
- Motion: 150ms ease transitions; status changes animate color only (no layout jumps); streaming text appends without scroll jank (§6.6).

### 3.4 Core component inventory (build once, reuse)

`Button` (primary/secondary/ghost/danger; loading spinner state; disabled reason via tooltip) · `IconButton` · `Input` · `Textarea` (auto-grow) · `Select` · `Checkbox` · `Modal` (focus trap, Esc close, sizes sm/md/lg) · `ConfirmDialog` (danger variant) · `Toast` (success/error/info; error toasts persist until dismissed + copy button) · `StatusPill` · `StatusDot` · `Badge` (branch/project chips, monospace) · `Card` · `Tabs` · `Tooltip` · `Skeleton` · `EmptyState` (icon + title + hint + optional CTA) · `ErrorBanner` (inline, retry action) · `ConnectionPill` · `CodeBlock` (monospace, copy button with "Copied" feedback) · `DiffView` · `FileStateBadge` · `RelativeTime` (auto-updating, title=absolute timestamp) · `CopyablePath` (monospace + copy button) · `CommandHint` (copyable shell command for fix instructions).

---

## 4. App Shell & Navigation

### 4.1 Shell layout (all pages)

```
┌──────────────────────────────────────────────────────────────────────┐
│ TOPBAR  ◆ Orqa        [● Connected]        [⚠ 2 need you] [◐] [⚙]   │
├────────────┬─────────────────────────────────────────────────────────┤
│ SIDEBAR    │  MAIN CONTENT (routed page)                             │
│            │                                                         │
│ ▸ Dashboard│                                                         │
│ ▸ Projects │                                                         │
│ ▸ Settings │                                                         │
│            │                                                         │
│ PROJECTS   │                                                         │
│ ▾ my-app   │                                                         │
│   ● orqa-1 │   (● = agent status dot; click → workspace)             │
│   ● orqa-2 │                                                         │
│ ▸ website  │                                                         │
└────────────┴─────────────────────────────────────────────────────────┘
```

- **Topbar:** brand (→ `/`); `ConnectionPill` (Connected / Reconnecting… / Disconnected — §6.1); global **needs-you badge** (count of pending permissions across all sessions; click → `/` dashboard; hidden when 0); theme toggle (◐, persists to settings); settings gear.
- **Sidebar:** nav links with active state; below, collapsible project tree (project → worktrees with status dots + needs-you amber highlight). Collapsible to icons at <1280px; hidden behind hamburger at <768px.
- **Global layers:** toast stack (bottom-right), modal root, reconnect banner (top of main when disconnected), first-run doctor banner (§5.5).
- **404 page** for unknown routes; **error boundary** fallback with reload button (never white-screen).

### 4.2 Routes

| Route | Page | Stories |
| --- | --- | --- |
| `/` | Dashboard (agent board) | US-024–031, 102, 103 |
| `/projects` | Projects list + Add Project modal | US-001, 003–009 |
| `/projects/:projectId` | Project detail + worktrees + Create Worktree modal | US-010–020 |
| `/worktrees/:worktreeId` | Workspace (Rich Chat + Changes panel) | US-021–023, 032–096 (chat/git), 061–065 |
| `/settings` | Settings (Appearance / Doctor / Data & Logs / About) | US-104, 108–112, 114, 069 |
| `*` | 404 | — |

### 4.3 Navigation flow

```
First run → Dashboard (empty) → [Add project] → Projects → Add modal
→ Project detail → [New worktree + prompt] → Workspace (agent starts)
→ Dashboard (monitor all) → click card → Workspace
→ Workspace: Chat tab ⇄ Changes tab → commit/push → mark done → Dashboard
Any page → Settings → Doctor (fix env) → back
```

---

## 5. Pages — Full Specifications

### 5.1 Dashboard `/`

**Purpose:** one board for every agent across every project (US-024). The daily home screen.

```
┌───────────────────────────────────────────────────────────────────┐
│ Dashboard                          Filter: [All projects ▾]       │
│                                                                   │
│ ⚠ NEEDS YOU (2)                                                   │
│ ┌─────────────────────────────┐ ┌─────────────────────────────┐   │
│ │ ● auth-flow      [Needs you]│ │ ● fix-tests      [Needs you]│   │
│ │ my-app · orqa-1 · feat/auth │ │ website · orqa-3 · fix/tests│   │
│ │ "Wants to run: npm test"    │ │ "Wants to edit src/db.ts"   │   │
│ │ 12s ago                     │ │ 1m ago                      │   │
│ └─────────────────────────────┘ └─────────────────────────────┘   │
│ ⚙ WORKING (1)                                                     │
│ ┌─────────────────────────────┐                                   │
│ │ ● refactor-api    [Working] │  …                                │
│ │ "Editing src/routes.ts"     │                                   │
│ └─────────────────────────────┘                                   │
│ ○ IDLE (2)  ▸ cards…                                              │
│ ✓ DONE & EXITED (3)  ▸ collapsed by default                       │
└───────────────────────────────────────────────────────────────────┘
```

**Agent card:** session/worktree name (title), project chip + branch chip (monospace, truncate with tooltip), `StatusPill`, one-line activity preview (latest event: tool call summary or message snippet, truncated — US-031), `RelativeTime` of last activity. Whole card clickable → workspace (US-029). Needs-you cards: amber left border + subtle amber background tint.

**Groups:** Needs you → Working → Idle → Done & Exited (last collapsed, expandable). Group headers show counts (US-027). Cards move between groups live via WS with color transition, no full-page reload (US-030).

**Filter:** project dropdown (All + each project), persists in URL query `?project=` (US-028).

**States:**
- Loading: 4 skeleton cards.
- Empty, no projects: `EmptyState` "No projects yet" + first-run hint (US-103): 3 steps — ① Run environment check (link `/settings#doctor`) ② Add your git project (button → Add modal) ③ Create a worktree with a task.
- Empty, projects exist but no agents: "No agents yet — open a project and create a worktree" + project links.
- Filter yields nothing: "No agents in this project" + clear-filter action.
- Disconnected: stale cards + banner (§6.1); cards non-interactive except navigation.

**Data:** `GET /api/sessions?include=worktree,project` (or composite `GET /api/board`), WS `session.updated`, `permission.requested/resolved`, `chat.event` (for preview line).

---

### 5.2 Projects `/projects`

```
┌───────────────────────────────────────────────────────────────────┐
│ Projects                                        [+ Add project]   │
│ ┌───────────────────────────────────────────────────────────────┐ │
│ │ my-app          ~/code/my-app        3 worktrees · 2 agents   │ │
│ │ registered 2d ago                              [Open] [⋯]     │ │
│ ├───────────────────────────────────────────────────────────────┤ │
│ │ website         ~/code/website       1 worktree  · 0 agents   │ │
│ └───────────────────────────────────────────────────────────────┘ │
└───────────────────────────────────────────────────────────────────┘
```

**Row/card:** name, `CopyablePath`, worktree count, active agent count (with status dots), created `RelativeTime`. Click → project detail. Kebab menu: Remove (danger).

**Add Project modal (US-001, 003, 008, 009):**
- Fields: **Repository path** (required, text, monospace; helper: "Absolute path to an existing git repository"), **Name** (required, defaults to folder name, editable).
- Validation (zod): path non-empty; on submit backend validates → inline errors: "Path does not exist", **"Not a git repository"** (US-008), **"This repository is already registered as 'X'"** with link to existing project (US-009).
- Submit: loading state, double-submit guarded; success → toast + close + navigate to new project detail.
- Note: creating a brand-new empty repo is **V2 — do not build** (US-002 excluded).

**Remove project (US-006, 007):** `ConfirmDialog`. If worktrees/agents exist → danger variant listing them: "This project has 3 worktrees and 2 running agents. Removing it terminates agents and deletes worktree folders. This cannot be undone." Require typed confirmation? No — single confirm button is enough, but button label explicit: "Remove project & delete worktrees". Success → toast, list refresh.

**States:** loading skeletons; empty → "No projects registered" + Add CTA; error → `ErrorBanner` with retry.

---

### 5.3 Project detail `/projects/:projectId`

```
┌───────────────────────────────────────────────────────────────────┐
│ ← Projects / my-app                    [Remove]  [+ New worktree] │
│ ~/code/my-app                                                     │
│                                                                   │
│ WORKTREES (3)                                                     │
│ ┌───────────────────────────────────────────────────────────────┐ │
│ │ ● orqa-1  auth-flow     feat/auth ← main   [Working]          │ │
│ │   created 2h ago              [Open] [Mark done] [Delete]     │ │
│ │ ✓ orqa-2  fix-tests     fix/tests ← main   [Done]             │ │
│ └───────────────────────────────────────────────────────────────┘ │
└───────────────────────────────────────────────────────────────────┘
```

**Header:** breadcrumb, project name, `CopyablePath`, Remove (same flow as §5.2), **+ New worktree** primary button.

**Worktree row (US-014, 015):** status dot, worktree id (monospace), name, branch chip `feat/auth ← main` (branch ← base), agent `StatusPill`, created time. Actions: **Open** → workspace; **Mark done** (US-017: confirm inline "Agent will be released", sets worktree done + stops agent); **Delete** (US-018/019 below). Row click → workspace. (Rename is V2 — no rename UI.)

**Create Worktree modal (US-010, 011, 012, 013, 020):**
- **Task prompt** (required, auto-grow textarea, placeholder "Describe the task for the agent… e.g. Implement the login flow from docs/auth.md"). This prompt is sent to the agent as its first message.
- **Branch name** (optional; as user types the prompt, auto-suggest a slug e.g. `feat/login-flow` — US-012; user can override — US-011; show prefix hint; validate charset `a-z0-9-/_`).
- **Base branch** (Select, defaults to repo's current branch; options from `GET /api/projects/:id/branches` — US-013).
- Submit label: **"Create worktree & start agent"**. Loading state (this does git worktree + branch + agent spawn — can take seconds; show progress text "Creating branch… Starting agent…").
- Errors inline: **"Branch 'X' already exists"** (US-020), git failures verbatim, agent spawn failure (worktree created but agent failed → navigate to workspace showing exited banner with reason + Restore/Retry).
- Success → navigate straight to `/worktrees/:id` (agent already working on the prompt).

**Delete worktree (US-018, 019):** backend pre-check `GET /api/worktrees/:id/git/status` → if uncommitted changes: danger dialog "This worktree has uncommitted changes (N files). Deleting removes the branch and folder permanently." List first few file names. Confirm label "Delete anyway". If clean: standard confirm. Success → toast + refresh.

**States:** loading; empty worktrees → "No worktrees yet — create one to start an agent" + CTA; invalid projectId → 404-style inline with back link.

---

### 5.4 Worktree Workspace `/worktrees/:worktreeId` — THE main screen

Two-pane layout: **Rich Chat (left, ~60%)** + **Changes panel (right, ~40%, resizable, collapsible)**. At <1024px: tabs `Chat | Changes` (URL `?tab=`). Header spans both.

```
┌───────────────────────────────────────────────────────────────────┐
│ ← my-app / orqa-1 · auth-flow    feat/auth ← main   [● Working]   │
│                    [Stop] [Reset] [Mark done] [⋯ Terminate/Delete]│
├──────────────────────────────────────┬────────────────────────────┤
│ RICH CHAT                            │ CHANGES                    │
│                                      │ feat/auth  ↑2 ↓0  [Fetch]  │
│ ┌ user ────────────────────────────┐ │ last: a1b2c3 "init"        │
│ │ Implement the login flow…        │ │ ─────────────────────────  │
│ └────────────────────────── 12:01 ─┘ │ [Stage all] [Unstage all]  │
│ ┌ agent ───────────────────────────┐ │ ☑ M src/auth.ts   [staged] │
│ │ I'll start by reading…           │ │ ☐ M src/db.ts   [unstaged] │
│ │ ▸ 🔧 Read src/auth.ts        ✓  │ │ ☐ ? src/new.ts  [untracked]│
│ │ ▸ 🔧 Edit src/auth.ts   [diff ▾]│ │ ─────────────────────────  │
│ │ ▸ 💭 Thinking… (collapsed)       │ │ DIFF: src/auth.ts          │
│ │ ▸ 📋 Plan (3/5 done)             │ │ [vs HEAD ▾]  [⟳ Refresh]   │
│ │ ┌ PERMISSION ─────────────────┐  │ │ @@ -10,6 +10,9 @@          │
│ │ │ Run command: npm test        │  │ │ - old line   (red)         │
│ │ │ [Approve]  [Deny]            │  │ │ + new line   (green)       │
│ │ └─────────────────────────────┘  │ │ ─────────────────────────  │
│ └────────────────────────── 12:02 ─┘ │ Commit message…            │
│                                      │ [        textarea        ] │
│ ● Agent is working…                  │ [Commit 2 files]  [Push ↑2]│
│ ┌──────────────────────────────────┐ │                            │
│ │ Message the agent… (Enter ↵)     │ │                            │
│ │                       [Send ➤]   │ │                            │
│ └──────────────────────────────────┘ │                            │
└──────────────────────────────────────┴────────────────────────────┘
```

#### 5.4.1 Header

- Breadcrumb (project → worktree), worktree name, branch chip `feat/auth ← main` (monospace, tooltip full paths).
- Agent `StatusPill` (live).
- Actions by state:
  - `working`: **Stop** (cancels current turn — US-032; instant, no confirm; pill → idle when turn ends).
  - always (except exited): **Reset** (US-035; confirm "Start a fresh session? Current conversation stays readable; agent memory resets."), **Mark done** (US-037; confirm inline; sets done, releases agent).
  - kebab ⋯: **Terminate** (US-033/034; danger confirm "Terminate agent session?"), **Delete worktree** (US-018/019 flow from §5.3).
  - `exited`: **Restore** primary button (US-038; §5.4.5).
- All destructive actions: `ConfirmDialog`, double-submit guarded, disabled while pending.

#### 5.4.2 Rich Chat — event renderers (F15; every ACP event type has a defined UI)

Render `ChatEvent[]` in `seq` order. Each renderer:

| Event type | UI |
| --- | --- |
| `user_message` | Right-aligned bubble, accent-soft bg, text (multi-line preserved), timestamp (US-056), delivery chip: `queued` (amber "Queued — sends when turn ends"), `failed` (red + **Retry** button — US-045). Optimistic append on send (US-044). |
| `agent_message` | Left-aligned block, markdown-plain text (NO markdown rendering in V1 — plain text + code fences as `CodeBlock`), **streaming**: chunks append live with caret indicator (US-047); finalizes on turn end. |
| `tool_call` | Collapsible card (US-048/049): icon by kind (Read/Edit/Run/Search/Other), title e.g. "Edit src/auth.ts", status spinner→✓/✗, expanded body = tool details; **Edit calls show inline unified diff** (US-050) via `DiffView`; Run calls show command in `CodeBlock` + output when available. Collapsed by default except failed calls. |
| `thinking` | Muted italic collapsible "💭 Thinking…" block, collapsed by default (US-051). |
| `plan` | "📋 Plan" card with checklist; updates replace items in place, done items struck (US-052). |
| `permission` | **Permission card** — see §5.4.3. |
| `error` | Red-tinted card: agent/adapter error text verbatim, timestamp, optional Retry hint (US-057). Never swallowed. |
| `system` | Centered muted line: "Session started", "Session restored", "Turn cancelled", "Agent exited (reason)". |

**Chat behaviors:**
- Auto-scroll to bottom on new events **only if user is near bottom**; otherwise show floating "↓ New messages" jump button (never yank scroll — US-055).
- Full history scrollback from `GET /api/sessions/:id/events` (paginate older with `?before=seq`; initial load = last 200 events + "Load earlier" button).
- `CodeBlock` copy button with "Copied ✓" feedback (US-054).
- Timestamps: `RelativeTime` inline, absolute on hover (US-056).
- Processing indicator above composer while `working`: pulsing dot + "Agent is working…" (US-046).
- Long content: code blocks horizontal-scroll (no page overflow); messages wrap; huge tool outputs collapsed with "Show more".

#### 5.4.3 Permission flow (US-058, 059, 027)

- On `permission.requested` WS event: amber card appears in chat **and** pins to a sticky strip above composer if scrolled away ("Agent needs you: Run `npm test` — [Review]"). Global topbar count +1; dashboard card flips to Needs you; sidebar dot amber.
- Card content: **what exactly the agent wants** (command text / file path + diff preview for edits / tool name + raw options), kind icon, request time.
- Buttons: **Approve** (primary) / **Deny** (secondary). No "always allow" in V1 (V2 — do not build).
- Click → `POST /api/permissions/:id/respond`; buttons disable + spinner while pending; on `permission.resolved` event card collapses to one line: "✓ Approved: Run npm test" / "✗ Denied" (state persists across reload — from `PermissionRequest` table).
- Multiple pending: each card independent; sticky strip shows count + first.
- Reconnect/reload: pending permissions re-fetched and re-shown (never lost).
- Race guard: responding to an already-resolved request → graceful "Already answered" info toast, card syncs.

#### 5.4.4 Composer (US-039, 040, 041, 042, 045)

- Auto-grow textarea (1–8 rows), placeholder "Message the agent…".
- **Enter = send, Shift+Enter = newline** (US-040). Hint text under composer.
- Send button: disabled when trimmed-empty or disconnected (tooltip explains why). Double-send guarded (disable until ack).
- **Busy rule (V1):** if agent `working`, message is **auto-queued** (FIFO) — bubble shows amber "Queued" chip; daemon flushes queue on turn end → chip becomes sent. Helper text appears: "Agent is busy — message will send when the current turn ends. Use Stop to interrupt now." (Steering = Stop + send; do NOT build mid-turn injection.)
- Send failure: bubble red "Failed to send" + **Retry** (re-POST same text) (US-045).
- No file attachment button (V2 — do not build).

#### 5.4.5 Session lifecycle banners (US-038, 061–065)

- **Exited:** red banner above chat: "Agent exited — {exit_reason}. Conversation is still readable." Buttons: **Restore** (primary), **Start fresh** (reset). Transcript fully readable/scrollable while exited (US-065 display record).
- **Restore flow:** click → banner spinner "Restoring conversation…" → daemon spawns adapter + `session/load` → success: banner gone, system event "Session restored", status `idle`, composer enabled, user can type "continue" (US-061/062). Replay events are deduped by daemon — UI must not duplicate bubbles (dedupe by `seq`).
- **Restore failure:** banner turns to error variant: "Couldn't restore: {reason}. Transcript remains available." Buttons: **Retry restore**, **Start fresh** (US-063/064).
- **Daemon restart while open:** reconnect (§6.1) → refetch session → if `exited`, show exited banner; transcript intact from DB.

#### 5.4.6 Changes panel — review & ship (F19 + F42)

**Branch header (US-092–095):** current branch (monospace), `↑ahead ↓behind` vs remote, **Fetch** button (spinner; updates counts — US-094), last commit line: short hash + subject + relative time (US-095). No remote configured → muted "No remote" and Push disabled with tooltip.

**File list (US-074, 078, 081–084):**
- Sections or badges: **Staged** / **Changes** (unstaged) / **Untracked** — each file: state badge (`M`/`A`/`D`/`?` color-coded), path (monospace, truncate middle, tooltip full), checkbox.
- Checkbox checked = staged → toggle calls `POST /git/stage` / `POST /git/unstage` (per-file spinner, optimistic checkbox with rollback on error — US-082/083).
- **Stage all / Unstage all** buttons (US-084).
- Click file row → loads diff below (selected row highlighted).
- Header: **[⟳ Refresh]** (US-079) — refetches status + open diff. Auto-refetch also after: stage/unstage/commit/push/fetch mutations and when panel opens. (Live auto-update while agent edits = V2, do NOT build; a subtle hint "Agent edited files — refresh to see" may appear on `tool_call` edit events, clicking = refresh.)

**Diff view (US-075–077):**
- Unified diff, monospace 12–13px, added lines green bg tint / removed red bg tint, hunk headers muted, context lines plain.
- Toggle: **vs HEAD** (default) / **vs base branch** (`?against=base` — US-076).
- Untracked file → entire content shown as added (US-078). Binary → "Binary file changed". Deleted file → all-removed diff.
- Large diffs: render first 500 lines + "Show full diff" (virtualize if >2k lines); horizontal scroll for long lines; never break layout.
- Empty selection → hint "Select a file to see its diff". No changes → "Working tree clean ✓".

**Commit area (US-085–089):**
- Textarea "Commit message…" (required; trim; inline error "Write a commit message first" on attempt with empty — US-086).
- **Commit button** label dynamic: "Commit 2 files" (staged count). Disabled when: 0 staged (tooltip "Stage files first") or message empty or pending. Nothing-to-commit state: if status clean → muted "Nothing to commit — working tree clean" (US-088).
- On success: toast "Committed a1b2c3", clear message, refetch status + branch header + last commit. On failure: **error toast with git's real stderr** (verbatim, copyable) + inline red text (US-089). Never hide git errors.

**Push (US-090, 091, 096):**
- **Push** button with ahead count "Push ↑2". Disabled when ahead=0 (tooltip "Nothing to push") or no remote or pending.
- Success → toast "Pushed feat/auth → origin", refetch ahead/behind.
- Auth failure → error toast showing git's message + hint: "Git credentials are configured outside Orqa (SSH key / credential helper). See Settings → Doctor." (US-091).
- Rejected/conflict (non-fast-forward, merge conflict) → persistent inline `ErrorBanner`: "Push rejected / conflict detected. Resolve in your terminal (git pull / merge), then Refresh." + copyable `cd {worktree_path}` command (US-096). No in-app conflict resolution (out of scope).
- **Never offer force-push.** No pull/rebase/discard buttons in V1.

---

### 5.5 Settings `/settings`

Vertical sections with anchor nav (`#appearance`, `#doctor`, `#data`, `#about`).

**Appearance (US-104):** theme radio cards Dark / Light with live preview swatch; persists via `PATCH /api/settings` + instant `data-theme` switch (no reload). Syncs with topbar toggle.

**Environment / Doctor (US-109–111, 067, 068):**
- **Run checks** button (also auto-runs on first app load; results cached).
- Check rows, each: ✓/✗/⚠ icon, name, detail, and on failure a **fix instruction** with copyable command (`CommandHint`):
  | Check | Fail fix example |
  | --- | --- |
  | git installed | "Install git: https://git-scm.com" |
  | Claude CLI installed | "Install Claude Code, then re-run checks" (US-067) |
  | Claude authenticated | "Open your terminal and run `claude` to log in once, then re-run checks" (US-068) |
  | ACP adapter present | "Adapter missing — reinstall Orqa / see docs" |
  | Daemon reachable | "Start daemon: `orqa daemon run`" |
- Overall banner: all pass → green "Environment ready"; any fail → amber/red summary. First-run: if checks failed, global dismissible banner on all pages linking here.
- Re-run anytime; per-row last-checked time.

**Data & Logs (US-108, 112):**
- Data directory: `CopyablePath` (e.g. `~/.orqa`).
- Logs directory: `CopyablePath` + **Open logs folder** button → `POST /api/system/open-logs` (daemon opens OS folder; if unsupported → toast with path to open manually). (In-app log viewer = V2, do not build.)

**About (US-114, 069):** Orqa version, ACP adapter version, Claude CLI version (from doctor data), link to repo/docs.

**Connection info (US-105–107 context):** daemon URL/port (read-only), token status "Local session active". If API returns 401/403 → full-screen error state: "Access token invalid or expired. Restart the daemon or reopen via `orqa open`." with Retry button (US-107). No login form (US-105).

---

## 6. Global Systems & Behavior Rules

### 6.1 Connection & reconnect (US-099, 100)
- `ConnectionPill`: ● Connected (green) / ◌ Reconnecting… (amber, pulsing) / ○ Disconnected (red).
- WS drops → immediate Reconnecting; exponential backoff (1s, 2s, 4s… max 15s); banner over main: "Connection lost — reconnecting…". Reads served from cache (marked stale); **all mutations disabled** while disconnected (buttons disabled + tooltip).
- On reconnect: refetch board/session/permissions/git status; **dedupe chat events by `seq`** (no duplicates after replay); pill green; banner gone; toast "Reconnected" (info, once).
- Daemon restarted → sessions may be `exited`: UI reflects via refetch; workspace shows restore banner (§5.4.5).

### 6.2 Toasts
Success (green, 3.5s auto) · Info (neutral, 3.5s) · **Error (red, persistent until dismissed, copy-details button, shows real backend/git stderr)**. Max 4 stacked; older collapse. Every mutation has exactly one outcome toast — no silent failures.

### 6.3 Modals & confirmations
Focus trap, Esc/overlay close (except while submitting), initial focus on first field / cancel button for danger dialogs. Destructive confirms: danger styling, explicit verb labels ("Delete worktree", "Terminate agent"), consequences listed. Submit buttons: spinner + disabled while pending (double-submit impossible).

### 6.4 Forms & validation
zod schemas; validate on blur + submit; inline errors under fields (red, 12px); server errors mapped to fields when possible, else toast. Trim all inputs; branch charset validation; path must be absolute. Never allow whitespace-only submits.

### 6.5 Loading & empty states (US-101, 102)
Every data region has: skeleton (lists/cards), spinner (buttons/actions), empty state (icon + hint + CTA), error state (banner + retry). No region may ever be blank-without-explanation. Route-level suspense fallback = page skeleton.

### 6.6 Live updates & scroll
WS events patch TanStack Query caches (no full refetch storms). Chat auto-scroll only when near bottom (§5.4.2). Status pill changes animate color; cards reorder with 150ms transition. Relative timestamps tick every 30s.

### 6.7 Keyboard & a11y
Enter/Shift+Enter composer rule; Esc closes modals; all interactive elements focusable with visible focus ring; aria-labels on icon buttons; status never conveyed by color alone (pill text labels); contrast ≥ 4.5:1 both themes; `prefers-reduced-motion` respected.

### 6.8 Responsive
≥1280: full shell. 1024–1280: sidebar icons-only; workspace panes 55/45. 768–1024: workspace tabs (Chat | Changes); sidebar hamburger. <768: single column, cards stack, composer sticky bottom. (Native mobile = V3; this is just graceful browser resizing.)

### 6.9 Optimistic vs pessimistic
Optimistic: chat send (bubble + queued chip), stage checkboxes (rollback on error). Pessimistic (spinner → result): commit, push, fetch, create worktree, restore, terminate, delete — anything destructive or git-mutating. After every git mutation: refetch status + branch info.

---

## 7. Data Model (TypeScript — mirror of daemon entities)

```ts
type ID = string;

interface Project { id: ID; name: string; repo_path: string; created_at: string;
  worktree_count?: number; active_agent_count?: number; }

interface Worktree { id: ID; project_id: ID; name: string; branch: string;
  base_branch: string; path: string; status: 'active' | 'done'; created_at: string; }

type SessionStatus = 'not_started' | 'working' | 'idle' | 'waiting_for_human' | 'done' | 'exited';

interface AgentSession { id: ID; worktree_id: ID; name: string; cli: 'claude';
  status: SessionStatus; acp_session_id: string | null; pid: number | null;
  rules_source: string | null; exit_reason: string | null;
  created_at: string; updated_at: string; last_activity_at: string; }

type ChatEventType = 'user_message' | 'agent_message' | 'tool_call' | 'thinking'
  | 'plan' | 'permission' | 'error' | 'system';

interface ChatEvent { id: ID; session_id: ID; seq: number; type: ChatEventType;
  content: Record<string, unknown>;  // typed unions below
  delivery_state?: 'queued' | 'sent' | 'failed'; created_at: string; }

// content shapes:
// user_message: { text: string }
// agent_message: { text: string, streaming?: boolean }
// tool_call: { kind: 'read'|'edit'|'run'|'search'|'other', title: string,
//              status: 'pending'|'ok'|'error', detail?: string,
//              diff?: string, command?: string, output?: string }
// thinking: { text: string }
// plan: { items: { text: string; done: boolean }[] }
// permission: { permission_id: ID }   // details via PermissionRequest
// error: { message: string, source: 'agent'|'adapter'|'daemon' }
// system: { text: string }

interface PermissionRequest { id: ID; session_id: ID;
  request: { kind: 'run'|'edit'|'read'|'other'; title: string;
             command?: string; file_path?: string; diff?: string; raw?: unknown };
  status: 'pending' | 'approved' | 'denied';
  created_at: string; resolved_at: string | null; }

interface GitFileStatus { path: string; state: 'M'|'A'|'D'|'R'|'?';
  staged: boolean; }
interface GitStatus { files: GitFileStatus[]; branch: string;
  ahead: number; behind: number; has_remote: boolean;
  last_commit: { hash: string; subject: string; time: string } | null;
  clean: boolean; }
interface GitDiff { file: string; against: 'head'|'base';
  unified: string; binary: boolean; truncated?: boolean; }

interface DoctorCheck { id: 'git'|'claude_cli'|'claude_auth'|'adapter'|'daemon';
  ok: boolean; detail: string; fix?: string; checked_at: string; }

interface Settings { theme: 'dark'|'light'; [key: string]: unknown; }
```

**Session status machine (UI must follow):**
```
not_started → working ⇄ idle
working → waiting_for_human → working   (permission answered)
any live state → exited                  (crash/terminate/daemon restart)
idle/working → done                      (user marks done)
exited → idle                            (successful restore)
any → not_started                        (reset / start fresh)
```

---

## 8. API Contract (proposed — daemon implements; UI builds against this)

### 8.1 REST (all JSON; errors `{ error: { code, message, detail? } }` with proper HTTP codes; `message` shown to user verbatim when git/agent-related)

| Method & path | Purpose |
| --- | --- |
| `GET /api/health` | daemon liveness + version |
| `GET /api/board` | all sessions + worktree + project + pending permission summary (dashboard) |
| `GET /api/projects` · `POST /api/projects` `{path,name}` | list / register (409 duplicate, 422 not-a-repo) |
| `GET /api/projects/:id` · `DELETE /api/projects/:id` | detail / remove (terminates agents, deletes worktrees) |
| `GET /api/projects/:id/branches` | base-branch options |
| `GET /api/projects/:id/worktrees` · `POST` `{prompt,branch?,base_branch?}` | list / create + spawn agent (returns worktree + session) |
| `GET /api/worktrees/:id` · `DELETE /api/worktrees/:id` | detail / delete (branch+folder) |
| `POST /api/worktrees/:id/done` | mark done (releases agent) |
| `GET /api/worktrees/:id/session` | the V1 single session |
| `POST /api/sessions/:id/stop` | cancel current turn |
| `POST /api/sessions/:id/terminate` | kill session |
| `POST /api/sessions/:id/reset` | fresh session (same worktree) |
| `POST /api/sessions/:id/restore` | spawn adapter + session/load (200 restored / 409 not restorable + reason) |
| `POST /api/sessions/:id/done` | mark agent done |
| `POST /api/sessions/:id/messages` `{text}` | send or auto-queue → `{event, delivery_state}` |
| `POST /api/sessions/:id/messages/:eventId/retry` | retry failed send |
| `GET /api/sessions/:id/events?after=seq&before=seq&limit=` | transcript pagination |
| `GET /api/sessions/:id/permissions` | pending + recent |
| `POST /api/permissions/:id/respond` `{decision:'approve'|'deny'}` | answer (409 already resolved) |
| `GET /api/worktrees/:id/git/status` | GitStatus |
| `GET /api/worktrees/:id/git/diff?file=&against=head\|base` | GitDiff |
| `POST /api/worktrees/:id/git/stage` `{files:string[]}` / `unstage` | staging |
| `POST /api/worktrees/:id/git/commit` `{message}` | 200 `{hash}` / 422 git error verbatim |
| `POST /api/worktrees/:id/git/push` | 200 / 409 rejected-conflict / 401-ish auth error verbatim |
| `POST /api/worktrees/:id/git/fetch` | refresh ahead/behind |
| `GET /api/doctor` · `POST /api/doctor/run` | cached / fresh checks |
| `GET /api/settings` · `PATCH /api/settings` | theme etc. |
| `POST /api/system/open-logs` | daemon opens OS logs folder |

### 8.2 WebSocket `/ws` (server → client events; all carry `ts`)

| Event | Payload | UI reaction |
| --- | --- | --- |
| `hello` | `{session_statuses, pending_permissions}` | initial sync |
| `session.updated` | `{session}` | pills, groups, sidebar dots |
| `chat.event` | `{event: ChatEvent}` | append/dedupe by `seq`; streaming chunks update last agent_message |
| `permission.requested` | `{permission}` | card + sticky strip + counts |
| `permission.resolved` | `{permission}` | collapse card, counts−1 |
| `worktree.updated` / `project.updated` | entity | lists refresh |
| `queue.flushed` | `{session_id, event_ids}` | queued chips → sent |

Client → server: `{type:'subscribe', session_id}` when workspace open (optional optimization).

### 8.3 Auth
Daemon serves UI on loopback with token bootstrap (cookie or injected header). UI never shows a login form. 401/403 → §5.5 error screen. All fetches include credentials; WS carries token.

### 8.4 Mock mode (build UI before daemon exists)
MSW handlers for every endpoint + a `MockSocket` class emitting scripted events (streaming chunks, tool calls, permission requests, exit/restore, disconnect/reconnect). Fixtures: 2 projects, 4 worktrees, sessions in every status, one pending permission, dirty git tree with 6 files incl. untracked + binary, long diff (>600 lines), failed message, exited session with/without restorability. **Every state in this spec must be reachable in mock mode** — this is how the UI gets built bug-free before backend integration.

---

## 9. Bug-Prevention Rules (implement all — this is the "no UI bugs" contract)

1. **Double-submit impossible:** every mutation button disables + spins while pending; forms guard re-entry.
2. **No silent failures:** every mutation → success toast or persistent error toast with real message; every query error → inline banner + retry.
3. **Event dedupe by `seq`** on reconnect/restore/replay — chat must never show duplicate bubbles.
4. **Scroll anchoring:** never auto-scroll when user scrolled up; "↓ New messages" affordance instead.
5. **Overflow everywhere:** long paths/branches → middle-truncate + tooltip; long messages wrap; code/diffs horizontal-scroll inside their container; nothing may widen the page.
6. **Disabled ≠ mysterious:** every disabled button has a tooltip reason (empty message, nothing staged, disconnected, no remote…).
7. **Stale-while-reconnect:** cached data visible + stale banner; mutations blocked; no spinners-of-death.
8. **Race safety:** permission answered elsewhere → 409 handled gracefully; worktree deleted while open → 404 state with back link; status changed while confirm dialog open → dialog revalidates on confirm.
9. **Git truth:** always refetch status/branch after any git mutation; never trust local cache for staged counts.
10. **Large data:** chat paginates (200 initial); diffs cap + "show full"; tool outputs collapse; virtualize lists >200 rows.
11. **Validation:** trim everything; whitespace-only blocked; branch charset; absolute paths; commit message required.
12. **Focus & keyboard:** modal focus trap + Esc; composer Enter/Shift+Enter; focus rings; no keyboard traps.
13. **Time:** relative times tick; absolute on hover; never render raw ISO in UI; handle clock skew gracefully.
14. **Theme:** every component uses tokens — no hardcoded colors; both themes pass contrast; toggle instant, persisted, no flash on load (read before paint).
15. **Crash-proof:** route error boundary + 404; malformed event content → render safe fallback card ("Unsupported event"), never crash the tree.
16. **No layout shift:** status changes animate color, not size; skeletons match final dimensions.
17. **Copy feedback:** every copy action shows "Copied ✓".
18. **Destructive = confirmed:** terminate, delete worktree, remove project, reset — always ConfirmDialog with consequences.
19. **One agent per worktree:** UI never offers "new session" inside a worktree (V1 rule).
20. **No dead ends:** every empty/error state offers a next action.

---

## 10. QA Checklist (definition of done — test in mock mode, then against daemon)

**Global:** reconnect mid-stream → no dupes, queued chips resolve · disconnect → mutations disabled + tooltip · daemon restart → exited banner → restore happy + failure paths · theme toggle on every page, persisted, no flash · 404 route · error boundary (throw in a component) · all toasts dismissible, errors copyable · keyboard-only pass (tab through dashboard → workspace → commit) · narrow 768px: workspace tabs work, nothing overflows.

**Dashboard:** groups + counts correct live · needs-you appears on permission event, disappears on answer (both from workspace and from a second tab) · filter persists in URL · empty/first-run states · card click navigates.

**Projects:** add happy path · not-a-repo error · duplicate error with link · remove with worktrees warning · empty state.

**Project detail:** create worktree (prompt required; auto-branch suggestion; base select; branch-exists error) · spawn-failure → workspace exited banner · mark done · delete dirty warning lists files · delete clean.

**Workspace chat:** streaming renders live · every event type renders (fixture each) · tool card expand/collapse + inline edit diff · thinking collapsed · plan updates in place · code copy · history pagination · scroll-up + jump button · timestamps.

**Permissions:** card + sticky strip + topbar count + dashboard flip · approve/deny · reload keeps pending · double-answer 409 graceful · multiple pending independent.

**Composer:** Enter/Shift+Enter · empty disabled · busy → queued chip → flushed on turn end · failed → retry works · disconnected disabled.

**Changes:** file states correct · stage/unstage + rollback on error · stage all · diff vs HEAD/base toggle · untracked full-added · binary note · refresh · commit validation + success clears + error verbatim · nothing-to-commit state · push ahead-count gating · auth error hint · conflict banner with cd command · fetch updates counts.

**Settings:** doctor run + per-check fix hints copyable · first-run banner links here · open-logs fallback toast · data paths copyable · versions shown · 401 screen.

---

## 11. V1 Story Coverage Matrix (all 105 — nothing skipped)

| Stories | Where implemented |
| --- | --- |
| US-001, 003, 008, 009 | §5.2 Add Project modal + validation |
| US-004, 005 | §5.2 list rows (counts, path, created) |
| US-006, 007 | §5.2 Remove + danger warning |
| US-010–013, 020 | §5.3 Create Worktree modal |
| US-014, 015 | §5.3 worktree rows |
| US-017 | §5.3 Mark done |
| US-018, 019 | §5.3 Delete + dirty warning |
| US-021–023 | Parallel agents = board + isolated worktrees (§5.1, §5.3); isolation is daemon/git guarantee, UI shows separate branches |
| US-024–031 | §5.1 Dashboard (board, statuses, groups, counts, filter, click, live, preview) |
| US-032, 033, 034, 035, 037 | §5.4.1 header actions + confirms |
| US-038 | §5.4.1 Restore + §5.4.5 |
| US-039–042, 044–046 | §5.4.4 composer + §5.4.2 user bubbles + indicator |
| US-047–052, 054–057 | §5.4.2 event renderers + chat behaviors |
| US-058, 059 | §5.4.3 permission flow |
| US-061–065 | §5.4.5 banners + transcript-readable-while-exited + §6.1 reconnect |
| US-066–069 | §5.5 Doctor (uses own CLI/login; errors + fixes; versions in About) |
| US-070, 072, 073 | Daemon reads AGENTS.md at spawn; UI: rules indicator chip in workspace header (tooltip: rules_source path); editing rules = edit file in repo, next spawn picks up (hint in tooltip) |
| US-074–079 | §5.4.6 file list + diff + refresh |
| US-081–096 | §5.4.6 staging / commit / push / branch header / conflict guidance |
| US-097–104 | §4 shell, §6.1 connection, §6.5 loading/empty, §5.1 first-run hint, §3/§5.5 theme |
| US-105–108 | §8.3 no-login bootstrap, loopback note in Settings, §5.5 401 screen, data dir |
| US-109–112, 114 | §5.5 Doctor + Data & Logs + About |

*(US-002, 016, 036, 043, 053, 060, 071, 080, 113, 115–120 are V2 — intentionally absent, see §12.)*

---

## 12. OUT OF SCOPE — V1 (do NOT build; these are planned later versions)

Terminal/xterm/PTY anywhere · file attachments · "always allow" permissions · rename worktree/session · live auto-updating diffs · in-app log viewer · create-new-empty-project · `.orqa/rules.md` fallback UI · markdown file rendering / file tree / file tabs / syntax highlighting beyond diff line colors / LSP · custom themes/fonts · multi-session per worktree · modes/model picker · other CLIs · subagents/handoffs · desktop app / PWA / mobile / widgets / push notifications · QR pairing / LAN toggle / tunnels · PR creation / commit history / pull / discard / force-push · plan-usage display · installer · CLI resource commands · i18n · analytics.

If the builder thinks something is missing: it is either in §11 (build it) or in this list (skip it). No third category.

---

## 13. Complete Diagram Pack (D1–D25) — normative, build exactly per these

> Mermaid blocks render in most dev tools; ASCII wireframes define layout. Where a diagram and prose disagree, the diagram wins for structure, the prose wins for wording. All statuses/routes/events match §7–§8.

### 13.1 System & Architecture

**D1 — System context (what talks to what; note: NO terminal anywhere)**

```mermaid
flowchart LR
  U["User in browser"] --> UI["Orqa Web UI - React SPA"]
  UI -->|"REST /api - JSON"| D["Orqa Daemon - local, loopback only"]
  UI <-->|"WebSocket /ws - live events"| D
  D --> DB[("SQLite - projects, worktrees, sessions, chat events, permissions, settings")]
  D -->|"spawn, kill, session/load"| AD["ACP adapter subprocess"]
  AD <-->|"ACP JSON-RPC over stdio"| CL["Claude Code CLI - user's own install and login"]
  D -->|"git commands per worktree"| GT["git worktrees - isolated branches and folders"]
  CL -->|"reads and edits files"| GT
  D -->|"reads at spawn time"| R["AGENTS.md in project repo"]
```

**D2 — Frontend data flow (WS event router + query cache)**

```mermaid
flowchart TD
  subgraph SPA["Browser - React SPA"]
    C["Page components"]
    Q["TanStack Query cache - REST data"]
    S["Zustand stores - connection, chat stream, theme"]
    RC["REST client - fetch with token"]
    WC["WS client - auto reconnect, backoff"]
    ER["Event router - dedupe chat events by seq"]
    C --> RC
    RC --> Q
    Q --> C
    WC --> ER
    ER -->|"session.updated / worktree.updated / project.updated / permission.*"| Q
    ER -->|"chat.event / queue.flushed"| S
    ER -->|"hello on reconnect"| SYNC["Full resync - board, session, events, permissions, git"]
    SYNC --> Q
    S --> C
  end
  RC <-->|"HTTP"| API["Daemon REST /api"]
  WC <-->|"WS"| WS["Daemon /ws"]
```

**D3 — React component tree (file/folder structure hint)**

```
<App>
├─ <ThemeProvider>              data-theme attr, no-flash bootstrap (D21)
├─ <QueryClientProvider>
├─ <ConnectionProvider>         WS client, pill state, mutation gate (D12)
├─ <ToastProvider>
├─ <ModalRoot>
└─ <AppShell>
   ├─ <Topbar>
   │  ├─ <BrandLink/> <ConnectionPill/> <NeedsYouBadge/> <ThemeToggle/> <SettingsLink/>
   ├─ <Sidebar>
   │  ├─ <NavLinks/>
   │  └─ <ProjectTree> → <WorktreeDot/>          status dots, amber when needs-you
   ├─ <ReconnectBanner/> <DoctorBanner/>
   └─ <Routes>
      ├─ <DashboardPage>
      │  ├─ <ProjectFilter/>                     persists ?project= in URL
      │  └─ <StatusGroup> ×4 → <AgentCard>
      │        └─ <StatusPill/> <ActivityPreview/> <RelativeTime/>
      ├─ <ProjectsPage>
      │  ├─ <ProjectRow/> …
      │  ├─ <AddProjectModal/>                   path+name, zod validation
      │  └─ <RemoveProjectConfirm/>              danger, lists consequences
      ├─ <ProjectDetailPage>
      │  ├─ <WorktreeRow/> …
      │  ├─ <CreateWorktreeModal/>               prompt, branch auto-suggest, base select
      │  ├─ <MarkDoneConfirm/> <DeleteWorktreeConfirm/>
      ├─ <WorkspacePage>                         ?tab=chat|changes below 1024px
      │  ├─ <WorkspaceHeader>
      │  │  ├─ <StatusPill/> <RulesChip/>        rules_source tooltip (US-072)
      │  │  └─ <StopButton/> <ResetConfirm/> <DoneConfirm/>
      │  │     <KebabMenu> → <TerminateConfirm/> <DeleteWorktreeConfirm/>
      │  ├─ <SessionBanner>                      exited | restoring | restore-failed (D9)
      │  ├─ <ChatPanel>
      │  │  ├─ <LoadEarlier/>
      │  │  ├─ <EventList> → renderers (D23):
      │  │  │    <UserBubble/> <AgentMessage/> <ToolCallCard/> <ThinkingBlock/>
      │  │  │    <PlanCard/> <PermissionCard/> <ErrorCard/> <SystemLine/>
      │  │  ├─ <JumpToLatest/>                   appears when scrolled up
      │  │  ├─ <PermissionStickyStrip/>
      │  │  └─ <Composer> → <QueuedHint/> <SendButton/>
      │  └─ <ChangesPanel>
      │     ├─ <BranchHeader/>                   branch, ahead/behind, Fetch, LastCommit
      │     ├─ <FileList> → <FileRow/>           checkbox + state badge
      │     ├─ <StageAllButton/> <UnstageAllButton/> <RefreshButton/>
      │     ├─ <DiffView/>                       against toggle head|base
      │     ├─ <CommitBox/>                      textarea + validation + CommitButton
      │     └─ <PushButton/> <ConflictBanner/>
      ├─ <SettingsPage>
      │  ├─ <AppearanceSection/> <DoctorSection/> <DataLogsSection/> <AboutSection/>
      ├─ <NotFoundPage/>                         route *
      ├─ <TokenErrorScreen/>                     401/403 full-screen (US-107)
      └─ <ErrorBoundary/>                        route-level, never white-screen
```

**D4 — Route & modal navigation map**

```mermaid
flowchart TD
  D["/ Dashboard"] -->|"click agent card"| W["/worktrees/:id Workspace"]
  D -->|"empty-state CTA"| AP["Add Project modal"]
  P["/projects Projects"] -->|"row click"| PD["/projects/:id Detail"]
  P -->|"Add project button"| AP
  AP -->|"success"| PD
  PD -->|"New worktree"| CW["Create Worktree modal"]
  CW -->|"success - agent already starts"| W
  PD -->|"worktree row click"| W
  W -->|"breadcrumb"| PD
  W -->|"mark done"| D
  S["/settings Settings"] -->|"environment fixed"| D
  D -.->|"sidebar"| P
  D -.->|"gear"| S
  P -.-> D
  NF["* 404 page"] -->|"back link"| D
```

**D5 — First-run journey (US-103, 067, 068)**

```mermaid
flowchart TD
  A["Open app first time"] --> B{"Doctor checks pass?"}
  B -->|"no"| C["Global banner - environment issues - link to Settings Doctor"]
  C --> E["Fix outside app - install git / Claude CLI - run claude login in own terminal"]
  E --> F["Re-run checks - all green"]
  B -->|"yes"| G["Dashboard empty state - 3-step hint"]
  F --> G
  G --> H["Add Project modal - path + name"]
  H --> I["Project detail - Create Worktree modal - task prompt"]
  I --> J["Workspace - agent starts working on prompt"]
  J --> K["Dashboard - monitor parallel agents"]
```

**D6 — Daily loop (the product's core journey)**

```mermaid
flowchart LR
  A["Dashboard - who needs you?"] --> B["Open workspace"]
  B --> C["Chat - answer question / approve permission"]
  C --> D["Agent works - watch stream and tool cards"]
  D --> E["Changes - review diffs"]
  E --> F["Stage - Commit - Push"]
  F --> G["Mark done"]
  G --> A
```

**D7 — Responsive layouts**

```
≥1280px  FULL                          768–1024px  TABS                 <768px  SINGLE COLUMN
┌────┬──────────────────────┐          ┌──┬───────────────────┐         ┌───────────────────┐
│SIDE│ TOPBAR               │          │≡ │ TOPBAR            │         │ ≡  TOPBAR         │
│BAR ├───────────┬──────────┤          ├──┴───────────────────┤         ├───────────────────┤
│    │ CHAT      │ CHANGES  │          │ [Chat] [Changes]     │         │ [Chat] [Changes]  │
│    │           │          │          │ active tab full-width│         │ cards stack       │
│    │ composer  │ commit   │          │                      │         │ composer sticky   │
└────┴───────────┴──────────┘          └──────────────────────┘         └───────────────────┘
sidebar: full → icons-only (1024–1280) → hamburger drawer (<1024)
```

**D8 — Screen & state wireframes (all screens/states not drawn in §5)**

*D8a — Settings page*
```
┌──────────────────────────────────────────────────────────────┐
│ Settings        [Appearance] [Doctor] [Data & Logs] [About]  │
│ ── APPEARANCE ──                                             │
│  ┌────────────┐  ┌────────────┐                              │
│  │ ◉ Dark     │  │ ○ Light    │   live preview swatches      │
│  └────────────┘  └────────────┘                              │
│ ── ENVIRONMENT (DOCTOR) ──                    [Run checks]   │
│  ✓ git installed          v2.45                              │
│  ✓ Claude CLI installed   v1.x                               │
│  ✗ Claude authenticated   → Open your terminal, run `claude` │
│                             to log in once.  [Copy command]  │
│  ✓ ACP adapter present                                       │
│  ✓ Daemon reachable       127.0.0.1:7421                     │
│ ── DATA & LOGS ──                                            │
│  Data dir:  ~/.orqa                [Copy]                    │
│  Logs dir:  ~/.orqa/logs           [Copy] [Open logs folder] │
│ ── ABOUT ──                                                  │
│  Orqa v0.1.0 · adapter v1.x · Claude CLI v1.x                │
└──────────────────────────────────────────────────────────────┘
```

*D8b — Add Project modal*
```
┌──────────── Add project ────────────┐
│ Repository path *                   │
│ [/home/me/code/my-app            ]  │
│  Absolute path to an existing repo  │
│ Name *                              │
│ [my-app                          ]  │
│ ⚠ Not a git repository   (inline)   │
│           [Cancel]  [Add project]   │
└─────────────────────────────────────┘
```

*D8c — Create Worktree modal*
```
┌──────── New worktree & agent ────────┐
│ Task prompt *                        │
│ ┌──────────────────────────────────┐ │
│ │ Implement the login flow from    │ │
│ │ docs/auth.md…                    │ │
│ └──────────────────────────────────┘ │
│ Branch name (optional)               │
│ [feat/login-flow        ] ← suggested│
│ Base branch                          │
│ [main ▾]                             │
│   [Cancel]  [Create & start agent]   │
│ ⚠ Branch 'feat/x' already exists     │
└──────────────────────────────────────┘
```

*D8d — Danger confirm (delete dirty worktree)*
```
┌──────── Delete worktree? ────────────┐
│ ⚠ orqa-1 has uncommitted changes:    │
│   M src/auth.ts   M src/db.ts   +2   │
│ Deleting removes the branch and      │
│ folder permanently.                  │
│        [Cancel]  [Delete anyway]     │
└──────────────────────────────────────┘
```

*D8e — Dashboard first-run empty state*
```
┌───────────────────────────────────────────────┐
│            ◆  No projects yet                 │
│   Get started in 3 steps:                     │
│   ① Run environment check   [Open Doctor]     │
│   ② Add your git project    [Add project]     │
│   ③ Create a worktree with a task prompt      │
└───────────────────────────────────────────────┘
```

*D8f — Workspace: exited & restore-failed banners*
```
┌──────────────────────────────────────────────────────────────┐
│ ⚠ Agent exited — adapter process died. Conversation readable.│
│                              [Restore]  [Start fresh]        │
├──────────────────────────────────────────────────────────────┤
│ ✗ Couldn't restore: session not loadable. Transcript stays.  │
│                        [Retry restore]  [Start fresh]        │
└──────────────────────────────────────────────────────────────┘
   (chat below remains fully scrollable in both states)
```

*D8g — Permission card: 3 states*
```
PENDING                          APPROVED (collapsed)         DENIED (collapsed)
┌─────────────────────────────┐  ┌──────────────────────────┐ ┌──────────────────────────┐
│ ⚠ Agent needs you           │  │ ✓ Approved: Run npm test │ │ ✗ Denied: Edit db.ts     │
│ Run command: npm test       │  └──────────────────────────┘ └──────────────────────────┘
│ [Approve]  [Deny]           │
└─────────────────────────────┘
```

*D8h — Composer: 4 states*
```
IDLE                       BUSY (auto-queue)              FAILED MESSAGE              DISCONNECTED
┌────────────────────────┐ ┌────────────────────────┐    ┌ user bubble ────────────┐ ┌────────────────────────┐
│ Message the agent…     │ │ Agent busy — sends when│    │ fix the tests           │ │ Reconnecting…          │
│              [Send ➤]  │ │ turn ends. Stop to     │    │ ✗ Failed to send [Retry]│ │ (send disabled, tooltip│
│ Enter ↵ · Shift+Enter ⏎│ │ interrupt now.         │    └─────────────────────────┘ │  explains why)         │
└────────────────────────┘ │ [Queued chip on bubble]│                                └────────────────────────┘
                           └────────────────────────┘
```

*D8i — Changes panel: clean & conflict states*
```
CLEAN                              CONFLICT / PUSH REJECTED
┌──────────────────────────────┐   ┌──────────────────────────────────────────┐
│ feat/auth  ↑0 ↓0   [Fetch]   │   │ ✗ Push rejected — remote has new commits │
│ Working tree clean ✓         │   │ Resolve in your terminal, then Refresh:  │
│ Nothing to commit            │   │ cd ~/.orqa/…/orqa-1   [Copy]             │
│ [Commit disabled] [Push off] │   │                            [⟳ Refresh]   │
└──────────────────────────────┘   └──────────────────────────────────────────┘
```

*D8j — 401 screen & 404*
```
┌──────────────────────────────┐   ┌──────────────────────────────┐
│ 🔒 Access token invalid or   │   │ 404 — page not found         │
│ expired. Restart the daemon  │   │ [← Back to Dashboard]        │
│ or reopen via `orqa open`.   │   └──────────────────────────────┘
│ [Retry]                      │
└──────────────────────────────┘
```

*D8k — Reconnect banner (top of main, all pages)*
```
┌──────────────────────────────────────────────────────────────┐
│ ◌ Connection lost — reconnecting… (cached data shown, actions│
│   disabled)                                          [Retry] │
└──────────────────────────────────────────────────────────────┘
```

### 13.2 State Machines

**D9 — Agent session status (drives every pill, banner, and button set)**

```mermaid
stateDiagram-v2
  [*] --> not_started : worktree created
  not_started --> working : agent spawned and prompt sent
  working --> idle : turn ends or user Stop
  idle --> working : user message sent
  working --> waiting_for_human : permission requested
  waiting_for_human --> working : approved or denied
  working --> exited : crash or terminate or daemon restart
  idle --> exited : crash or terminate
  waiting_for_human --> exited : crash
  idle --> done : user marks done
  working --> done : user marks done
  exited --> idle : restore success via session load
  exited --> not_started : start fresh
  done --> not_started : reset
  done --> [*]
```

**D10 — Permission lifecycle**

```mermaid
stateDiagram-v2
  [*] --> pending : agent requests permission
  pending --> approved : user Approve
  pending --> denied : user Deny
  approved --> [*]
  denied --> [*]
  note right of pending : Card + sticky strip + topbar count + dashboard amber. Reload or reconnect re-fetches pending — never lost. Double-answer returns 409 — graceful info toast, card resyncs.
```

**D11 — Message delivery (composer + bubble chips)**

```mermaid
stateDiagram-v2
  [*] --> composing : user types
  composing --> sent : agent idle — POST succeeds
  composing --> queued : agent working — auto FIFO
  composing --> failed : network or daemon error
  queued --> sent : turn ends — queue flushed event
  queued --> failed : flush error
  failed --> sent : Retry succeeds
  failed --> failed : Retry fails again
  sent --> [*]
```

**D12 — Connection (pill + mutation gate)**

```mermaid
stateDiagram-v2
  [*] --> connected : WS hello received
  connected --> reconnecting : WS drops
  reconnecting --> reconnecting : backoff 1s 2s 4s up to 15s
  reconnecting --> connected : retry succeeds — full resync and seq dedupe
  reconnecting --> disconnected : 5 failed attempts
  disconnected --> reconnecting : next retry tick
  disconnected --> connected : retry succeeds
  note right of reconnecting : Mutations disabled in reconnecting AND disconnected. Cached reads shown with stale banner.
```

**D13 — Worktree lifecycle**

```mermaid
stateDiagram-v2
  [*] --> active : created with prompt — agent starts
  active --> done : user marks done — agent released
  active --> deleted : user deletes — dirty warning first
  done --> deleted : user deletes
  deleted --> [*]
```

**D14 — Changes panel: review → ship flow (all branches)**

```mermaid
flowchart TD
  L["Fetch git status"] --> C{"Any changed files?"}
  C -->|"no"| CL["Clean state — Nothing to commit — Commit disabled"]
  C -->|"yes"| DR["Dirty — file list + diff of selected file"]
  DR --> ST["Stage / unstage — checkbox or Stage all"]
  ST --> CM{"Staged more than 0 AND message valid?"}
  CM -->|"no"| DIS["Commit disabled — tooltip reason"]
  CM -->|"yes"| CO["Commit — spinner, double-submit guarded"]
  CO -->|"success"| RF["Toast with hash — clear message — refetch status + branch + last commit"]
  CO -->|"git error"| ER["Persistent error toast with git stderr verbatim + inline red text"]
  ER --> DR
  RF --> PH{"Ahead more than 0 AND remote configured?"}
  PH -->|"no"| PD["Push disabled — tooltip reason"]
  PH -->|"yes"| PU["Push — spinner"]
  PU -->|"success"| OK["Toast pushed — refetch ahead and behind"]
  PU -->|"auth error"| AE["Error toast + hint — credentials configured outside Orqa — see Doctor"]
  PU -->|"rejected or conflict"| CB["Persistent ConflictBanner — resolve in terminal — copyable cd command — Refresh"]
```

### 13.3 Sequence Diagrams (critical flows)

**D15 — Create worktree & spawn agent**

```mermaid
sequenceDiagram
  actor U as User
  participant UI as Web UI
  participant D as Daemon
  participant G as git
  participant A as ACP adapter
  participant C as Claude CLI
  U->>UI: Fill prompt, optional branch, base — submit
  UI->>UI: Disable button — progress text
  UI->>D: POST /projects/:id/worktrees
  D->>G: git worktree add -b branch path base
  G-->>D: ok
  D->>D: Insert Worktree + Session as not_started
  D->>A: Spawn adapter subprocess
  A->>C: Start claude in ACP mode
  D->>A: session/new
  A-->>D: acp_session_id
  D->>D: Save acp_session_id — status working
  D->>A: session/prompt with task + AGENTS.md rules
  D-->>UI: 201 worktree + session
  UI->>UI: Navigate to workspace
  D-->>UI: WS session.updated + chat.event stream
  Note over UI,D: Errors — branch exists 409 inline in modal. Spawn failure — worktree exists, workspace opens with exited banner + Restore.
```

**D16 — Send message: idle / busy-queued / failed**

```mermaid
sequenceDiagram
  actor U as User
  participant UI as Web UI
  participant D as Daemon
  participant A as Agent via ACP
  U->>UI: Type + Enter
  UI->>UI: Optimistic bubble — delivery pending
  UI->>D: POST /sessions/:id/messages
  alt agent idle
    D->>A: session/prompt
    D-->>UI: delivery_state sent
    A-->>D: session/update chunks
    D-->>UI: WS chat.event — streaming
  else agent working
    D->>D: Enqueue FIFO
    D-->>UI: delivery_state queued — amber chip
    Note over D: current turn ends
    D->>A: session/prompt — queued message
    D-->>UI: WS queue.flushed — chip becomes sent
  else network or daemon error
    D-->>UI: error
    UI->>UI: Bubble failed + Retry button
    U->>UI: Retry — re-POST same text
  end
```

**D17 — Permission request → answer**

```mermaid
sequenceDiagram
  participant A as Agent via ACP
  participant D as Daemon
  participant UI as Web UI
  actor U as User
  A->>D: session/request_permission
  D->>D: Insert PermissionRequest pending — session waiting_for_human
  D-->>UI: WS permission.requested + session.updated
  UI->>UI: Card + sticky strip + topbar count + dashboard amber
  U->>UI: Approve or Deny
  UI->>D: POST /permissions/:id/respond
  alt already answered elsewhere
    D-->>UI: 409 — info toast — card resyncs
  else normal
    D->>A: permission response
    D->>D: status approved or denied — session working
    D-->>UI: WS permission.resolved + session.updated
    UI->>UI: Collapse card to one line — count minus 1
  end
  Note over UI: Reload or reconnect — GET permissions — pending re-shown, never lost
```

**D18 — Daemon crash/restart → reconnect → restore**

```mermaid
sequenceDiagram
  participant D as Daemon
  participant UI as Web UI
  actor U as User
  participant A as New adapter
  Note over D: Daemon crashes or restarts — adapter subprocess dies with it
  UI->>UI: WS drop — Reconnecting pill + banner — mutations disabled
  UI->>D: Backoff retries 1s 2s 4s up to 15s
  D-->>UI: WS hello — statuses + pending permissions
  UI->>D: Refetch board, session, events, permissions, git status
  UI->>UI: Dedupe events by seq — pill Connected — banner gone
  Note over UI: Session now exited — red banner — transcript fully readable
  U->>UI: Click Restore
  UI->>D: POST /sessions/:id/restore
  D->>A: Spawn adapter + session/load with acp_session_id
  alt load supported and ok
    A-->>D: history replay — deduped, NOT re-appended to display record
    D-->>UI: session.updated idle + system event Session restored
    U->>UI: Types continue — agent has full context
  else not restorable
    D-->>UI: 409 + reason
    UI->>UI: Error banner — Retry restore or Start fresh — transcript stays
  end
```

**D19 — Streaming turn rendering (scroll + dedupe rules)**

```mermaid
sequenceDiagram
  participant D as Daemon
  participant WS as WS client
  participant ST as Chat store
  participant V as Chat view
  D-->>WS: chat.event agent_message chunk 1
  WS->>ST: Append or update last agent_message by seq
  ST->>V: Streaming text + caret
  D-->>WS: chat.event tool_call edit pending
  ST->>V: ToolCallCard with spinner
  D-->>WS: chat.event tool_call ok with diff
  ST->>V: Card checkmark + inline DiffView
  Note over V: Auto-scroll ONLY if near bottom — else JumpToLatest button
  D-->>WS: session.updated idle — turn end
  ST->>V: Finalize message — indicator off — flush queued chips
```

**D20 — Doctor & first-run banner**

```mermaid
sequenceDiagram
  participant UI as Web UI
  participant D as Daemon
  UI->>D: GET /doctor — cached — on first load
  alt any check failed
    UI->>UI: Global dismissible banner linking to Settings Doctor
    UI->>D: POST /doctor/run — user clicks Run checks
    D-->>UI: Fresh checks + fix hints
    UI->>UI: Copyable fix commands — e.g. run claude in own terminal
  else all pass
    UI->>UI: Green Environment ready
  end
```

**D21 — Theme: no-flash bootstrap + toggle**

```mermaid
flowchart LR
  A["index.html inline script — read localStorage before first paint"] --> B["Set data-theme on html element"]
  B --> C["React mounts — ThemeProvider reads same key"]
  C --> D["Toggle — set data-theme + localStorage + PATCH /settings"]
  D --> E["All components use CSS variables — instant switch, no reload, no flash"]
```

### 13.4 Data & Event Diagrams

**D22 — ER diagram (mirror of §7 types; V1 constraint noted)**

```mermaid
erDiagram
  PROJECT ||--o{ WORKTREE : has
  WORKTREE ||--o{ AGENT_SESSION : "hosts — V1 max 1 active"
  AGENT_SESSION ||--o{ CHAT_EVENT : "display record"
  AGENT_SESSION ||--o{ PERMISSION_REQUEST : asks
  PROJECT {
    string id PK
    string name
    string repo_path "unique"
    datetime created_at
  }
  WORKTREE {
    string id PK
    string project_id FK
    string name
    string branch
    string base_branch
    string path
    string status
    datetime created_at
  }
  AGENT_SESSION {
    string id PK
    string worktree_id FK
    string name
    string cli
    string status
    string acp_session_id "nullable — resume key"
    int pid "nullable"
    string rules_source "nullable"
    string exit_reason "nullable"
    datetime last_activity_at
  }
  CHAT_EVENT {
    string id PK
    string session_id FK
    int seq "per-session order — dedupe key"
    string type
    json content
    string delivery_state "nullable — queued|sent|failed"
    datetime created_at
  }
  PERMISSION_REQUEST {
    string id PK
    string session_id FK
    json request
    string status "pending|approved|denied"
    datetime created_at
    datetime resolved_at "nullable"
  }
  SETTINGS {
    string key PK
    json value
  }
```

**D23 — Chat event rendering decision tree (every event type has a home)**

```mermaid
flowchart TD
  E["chat.event arrives"] --> DD{"seq already seen?"}
  DD -->|"yes"| SKIP["Ignore — dedupe"]
  DD -->|"no"| T{"event.type"}
  T -->|"user_message"| UM["UserBubble + delivery chip + timestamp"]
  T -->|"agent_message"| AM{"streaming?"}
  AM -->|"yes"| AMS["Append chunk to last message + caret"]
  AM -->|"no"| AMF["Finalized message block + CodeBlocks"]
  T -->|"tool_call"| TC{"kind"}
  TC -->|"edit"| TCE["Card + inline DiffView"]
  TC -->|"run"| TCR["Card + CodeBlock command and output"]
  TC -->|"read / search / other"| TCO["Card + detail — expand/collapse"]
  T -->|"thinking"| TH["Collapsed muted block"]
  T -->|"plan"| PL["Checklist card — update in place"]
  T -->|"permission"| PM["PermissionCard pending — D10"]
  T -->|"error"| ERR["Red ErrorCard — verbatim, never swallowed"]
  T -->|"system"| SY["Centered muted line"]
  T -->|"unknown"| FB["Safe fallback card — never crash the tree"]
```

**D24 — Mutation → refetch map (never trust stale git data)**

| Mutation | Refetch / invalidate after success |
| --- | --- |
| stage / unstage / stage-all | git status (+ open diff if file affected) |
| commit | git status + branch header (ahead/behind, last commit) + clear message box |
| push | branch header (ahead/behind) |
| fetch | branch header (ahead/behind) |
| create worktree | project worktrees list + board; navigate to workspace |
| delete worktree / remove project | worktrees list / projects list + board; navigate away if open |
| mark done (worktree or session) | board + worktree row + session pill |
| stop / terminate / reset / restore | session + board; restore also refetches events (dedupe by seq) |
| respond permission | permissions + session pill + board counts |
| send message | optimistic bubble; server ack sets delivery_state; queue.flushed updates chips |
| theme | settings cache; data-theme instant |

**D25 — Error handling umbrella (every failure has a defined UI path)**

```mermaid
flowchart TD
  M["Any mutation or query fails"] --> K{"Error class"}
  K -->|"validation 422 field"| F["Inline field error — red 12px — fix and resubmit"]
  K -->|"git error"| G["Persistent error toast — stderr verbatim + copy — inline red text in panel"]
  K -->|"conflict / push rejected"| CB["ConflictBanner — resolve outside — cd command — Refresh"]
  K -->|"409 already resolved / branch exists"| C9["Graceful info toast or inline modal error — resync state"]
  K -->|"401 / 403"| T["Full-screen TokenErrorScreen — Retry — no login form"]
  K -->|"404 deleted while open"| NF["Inline not-found state — back link — lists refetch"]
  K -->|"network / WS down"| R["Reconnecting pill + banner — mutations disabled — backoff retry — resync on hello"]
  K -->|"unexpected / malformed"| EB["ErrorBoundary fallback or safe fallback card — reload button — never white-screen"]
```

---

*Spec version: V1.1 · 2026-12-29 · Added §13 Complete Diagram Pack (D1–D25). Source of truth: Orqa planning docs 01–07 (goal, 105 stories, data models, MVP freeze). Backend architecture/stack will be finalized in planning Steps 6–8; the API contract here is the proposed shape — build the UI against mock mode (§8.4) so integration is a swap, not a rewrite.*
