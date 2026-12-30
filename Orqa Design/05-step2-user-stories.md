# Step 2 — User Stories: **Orqa**

**Date:** 2026-12-29 · **Skill reference:** Step 2 "Write User Stories"
**Goal doc:** `04-step1-goal.md` · **Feature map:** `01-feature-inventory.md`

---

## Kaise padhein ye document

- **Format:** "User should be able to..." — user-centric, **technical implementation nahi** (skill 2.2: implementation baad mein decide hogi).
- **Tags:** **[C]** = Core (MVP ke bina adhoora) · **[N]** = Nice-to-have (V1 mein rakh sakte ho, prune bhi kar sakte ho) · **[O]** = Optional-V1 (sirf CLI section — F31 optional hai).
- **V1 vs V2:** Neeche pehle V1 MVP ki saari stories (granular), phir V2+ backlog ki stories — taaki kuch skip na ho, par scope creep bhi na ho.
- **Scope defaults (veto welcome):** MVP mein **1 worktree = 1 agent session** (F4 multi-session → V2). Modes (F11) → V2. Har story ke aage F-ID mapping hai.

---

# PART 1 — V1 MVP User Stories (120 stories)

## A. Projects (F1) — 9 stories

- ✅ **US-001 [C]** — User should be able to register an existing git repository as a project by giving its folder path.
- **US-002 [N]** — User should be able to create a brand-new empty project (fresh git repository) from the app.
- ✅ **US-003 [C]** — User should be able to give a project a name when registering it.
- ✅ **US-004 [C]** — User should be able to see a list of all registered projects.
- **US-005 [C]** — User should be able to see a project's details: path, worktrees, and active agents.
- ✅ **US-006 [C]** — User should be able to remove a project from the app.
- **US-007 [C]** — User should be able to see a warning before removing a project that still has worktrees or running agents.
- **US-008 [C]** — User should be able to see a clear error when the given path is not a git repository.
- ✅ **US-009 [C]** — User should be able to see that a repository is already registered (no duplicate projects).

## B. Worktrees — isolated task spaces (F2) — 11 stories

- **US-010 [C]** — User should be able to create a worktree with a task prompt — branch, folder, and agent start in one step.
- ✅ **US-011 [C]** — User should be able to optionally choose their own branch name for a new worktree.
- **US-012 [N]** — User should be able to get a branch name auto-suggested from the task prompt.
- ✅ **US-013 [N]** — User should be able to choose which base branch a new worktree starts from.
- ✅ **US-014 [C]** — User should be able to see all worktrees of a project.
- **US-015 [C]** — User should be able to see a worktree's details: branch, folder path, and agent status.
- **US-016 [N]** — User should be able to rename a worktree.
- **US-017 [C]** — User should be able to mark a worktree as done (its agent is released).
- ✅ **US-018 [C]** — User should be able to delete a worktree (branch and folder cleaned up).
- **US-019 [C]** — User should be able to see a warning before deleting a worktree that has uncommitted changes.
- ✅ **US-020 [C]** — User should be able to see a clear error when the chosen branch name already exists.

## C. Parallel work (F3) — 3 stories

- **US-021 [C]** — User should be able to run multiple agents at the same time in different worktrees.
- **US-022 [C]** — User should be able to run agents in multiple projects at the same time.
- **US-023 [C]** — User should be able to work without agents ever overwriting each other's files.

## D. Dashboard — one board (F5) — 8 stories

- **US-024 [C]** — User should be able to see every agent from every project on a single board.
- **US-025 [C]** — User should be able to see each agent's live status: working / needs you / idle / done / exited.
- **US-026 [C]** — User should be able to see agents grouped by status, with "needs you" on top.
- **US-027 [C]** — User should be able to see a count of how many agents need attention.
- **US-028 [C]** — User should be able to filter the board by project.
- **US-029 [C]** — User should be able to click an agent card to open its chat.
- **US-030 [C]** — User should be able to see status changes live without refreshing the page.
- **US-031 [N]** — User should be able to see a one-line preview of what each agent is currently doing.

## E. Agent lifecycle (F6) — 7 stories

- **US-032 [C]** — User should be able to stop an agent's current task mid-work.
- **US-033 [C]** — User should be able to terminate an agent session.
- **US-034 [C]** — User should be able to see a confirmation before terminating an agent.
- **US-035 [C]** — User should be able to reset/restart an agent session.
- **US-036 [N]** — User should be able to rename an agent session.
- **US-037 [C]** — User should be able to mark an agent as done.
- **US-038 [C]** — User should be able to restore an exited agent together with its conversation.

## F. Talking to agents (F7) — 8 stories

- **US-039 [C]** — User should be able to send a message/prompt to an agent.
- **US-040 [C]** — User should be able to write multi-line messages.
- **US-041 [C]** — User should be able to send a message while the agent is working, to steer it.
- **US-042 [N]** — User should be able to queue a message to be processed after the current task finishes.
- **US-043 [N]** — User should be able to attach a file to a message.
- **US-044 [C]** — User should be able to see their own sent messages in the chat history.
- **US-045 [C]** — User should be able to see a clear error when a message fails to send.
- **US-046 [C]** — User should be able to see an indicator that the agent is processing.

## G. Rich Chat — seeing the agent work (F15 + F8) — 14 stories

- **US-047 [C]** — User should be able to see the agent's replies streamed live as it works.
- **US-048 [C]** — User should be able to see tool calls (file read, file edit, command run) as structured cards.
- **US-049 [C]** — User should be able to expand/collapse a tool call's details.
- **US-050 [C]** — User should be able to see code diffs inline in the chat.
- **US-051 [N]** — User should be able to see the agent's thinking blocks (collapsible).
- **US-052 [N]** — User should be able to see the agent's plan/todo list updates.
- **US-053 [N]** — User should be able to see file attachments rendered in the chat.
- **US-054 [C]** — User should be able to copy code blocks from the chat.
- **US-055 [C]** — User should be able to scroll back through the full conversation history.
- **US-056 [N]** — User should be able to see timestamps on messages.
- **US-057 [C]** — User should be able to see agent/adapter errors clearly in the chat.
- **US-058 [C]** — User should be able to see a permission request with full details of what the agent wants to do.
- **US-059 [C]** — User should be able to approve or deny a permission request.
- **US-060 [N]** — User should be able to choose "always allow" for a repeated permission type.

## H. Persistence — restart survival (F9) — 5 stories

- **US-061 [C]** — User should be able to see their previous conversations after the app/daemon restarts.
- **US-062 [C]** — User should be able to continue a restored conversation with full context ("continue" just works).
- **US-063 [C]** — User should be able to see which sessions were restored and which need a manual restart.
- **US-064 [C]** — User should be able to see a clear message when a session cannot be restored.
- **US-065 [C]** — User should be able to find their agent's file changes intact after a crash.

## I. Claude Code connection (F10) — 4 stories

- **US-066 [C]** — User should be able to use their own installed Claude Code with its existing login.
- **US-067 [C]** — User should be able to see a clear error with fix steps when Claude Code is not installed.
- **US-068 [C]** — User should be able to see a clear error with login instructions when Claude Code is not authenticated.
- **US-069 [N]** — User should be able to see the Claude CLI / adapter version info.

## J. Project rules (F12) — 4 stories

- **US-070 [C]** — User should be able to put an AGENTS.md in the project root and have its rules applied to every new agent.
- **US-071 [N]** — User should be able to use a fallback rules file (`.orqa/rules.md`).
- **US-072 [N]** — User should be able to see an indicator that project rules were loaded for an agent.
- **US-073 [C]** — User should be able to edit the rules and have the next spawned agent use the updated rules.

## K. Reviewing changes — diff viewer (F19) — 7 stories

- **US-074 [C]** — User should be able to see the list of changed files in a worktree.
- **US-075 [C]** — User should be able to see a file's diff against the last commit.
- **US-076 [N]** — User should be able to switch the diff to compare against the base branch.
- **US-077 [C]** — User should be able to see added/removed lines color-highlighted.
- **US-078 [C]** — User should be able to see new (untracked) files in the changes list.
- **US-079 [C]** — User should be able to refresh the diff manually.
- **US-080 [N]** — User should be able to see the diff auto-update as the agent edits files.

## L. Shipping — git actions (F42) — 16 stories

- **US-081 [C]** — User should be able to see each file's state: staged / unstaged / untracked.
- **US-082 [C]** — User should be able to stage an individual file.
- **US-083 [C]** — User should be able to unstage a file.
- **US-084 [C]** — User should be able to stage all / unstage all files at once.
- **US-085 [C]** — User should be able to write a commit message.
- **US-086 [C]** — User should be able to see validation when the commit message is empty.
- **US-087 [C]** — User should be able to commit the staged changes.
- **US-088 [C]** — User should be able to see a "nothing to commit" state.
- **US-089 [C]** — User should be able to see the commit result — success, or git's real error message.
- **US-090 [C]** — User should be able to push the worktree's current branch to the remote.
- **US-091 [C]** — User should be able to see the push result, including auth errors, clearly.
- **US-092 [C]** — User should be able to see the current branch name.
- **US-093 [C]** — User should be able to see how many commits the branch is ahead/behind the remote.
- **US-094 [N]** — User should be able to fetch from the remote.
- **US-095 [N]** — User should be able to see the last commit's summary.
- **US-096 [C]** — User should be able to see a clear conflict error with guidance to resolve it outside the app.

## M. Web app basics (F25) — 8 stories

- **US-097 [C]** — User should be able to open the app in a browser.
- **US-098 [C]** — User should be able to navigate: dashboard → project → worktree → chat / changes.
- **US-099 [C]** — User should be able to see the connection status to the local daemon.
- **US-100 [C]** — User should be able to see the app reconnect automatically after a daemon restart.
- **US-101 [C]** — User should be able to see loading states while data is fetched.
- **US-102 [C]** — User should be able to see helpful empty states (no projects yet, no agents yet).
- **US-103 [N]** — User should be able to see a first-run hint explaining how to add the first project.
- **US-104 [N]** — User should be able to switch between dark and light theme.

## N. Local security (F35) — 4 stories

- ✅ **US-105 [C]** — User should be able to use the app on their own machine without a login screen.
- ✅ **US-106 [C]** — User should be able to trust that the app is reachable only from their own machine by default.
- ✅ **US-107 [C]** — User should be able to see a clear error when the access token is invalid or expired.
- **US-108 [N]** — User should be able to see where their data is stored locally.

## O. Health & debugging (F38 + logs) — 6 stories

- **US-109 [C]** — User should be able to run an environment health check (doctor).
- **US-110 [C]** — User should be able to see per-check results: git, Claude CLI, login status, adapter, daemon.
- **US-111 [C]** — User should be able to see fix instructions for each failed check.
- **US-112 [C]** — User should be able to see where logs live and open the logs folder. *(terminal ka debugging replacement)*
- **US-113 [N]** — User should be able to view recent daemon/adapter logs inside the app.
- **US-114 [N]** — User should be able to see the app version.

## P. CLI (F31 — OPTIONAL for V1) — 6 stories

- **US-115 [O]** — User should be able to list projects, worktrees, and agents from the CLI.
- **US-116 [O]** — User should be able to create a worktree and start an agent from the CLI.
- **US-117 [O]** — User should be able to send a message to an agent from the CLI.
- **US-118 [O]** — User should be able to get status as JSON for scripting.
- **US-119 [O]** — User should be able to start/stop the daemon from the CLI.
- **US-120 [O]** — User should be able to open the web UI from the CLI.

---

# PART 2 — V2+ Backlog User Stories (abhi BUILD nahi karni — sirf documented)

## Multi-session & modes (F4, F11)
- **V2-01** — User should be able to run multiple agent sessions inside one worktree.
- **V2-02** — User should be able to create mode presets (CLI + context) and pick one per worktree.
- **V2-03** — User should be able to choose the AI model per session.

## More CLIs (F10 expansion)
- **V2-04** — User should be able to add Cursor / OpenCode / agy / Codex agents through the same interface.

## Subagents & handoffs (F13, F14)
- **V2-05** — User should be able to spawn a subagent (planner / reviewer / implementer) from a parent agent.
- **V2-06** — User should be able to see subagents as tiles/rows linked to their parent.
- **V2-07** — User should be able to see a parent agent wake automatically when its subagent needs it.
- **V2-08** — User should be able to hand off work from one agent to another.
- **V2-09** — User should be able to let agents message each other.

## Files & reading (F18, F20, F21, F22, F23)
- **V2-10** — User should be able to browse the worktree's full file tree live.
- **V2-11** — User should be able to open any file and read it with syntax highlighting.
- **V2-12** — User should be able to read Markdown files rendered (incl. diagrams).
- **V2-13** — User should be able to keep multiple files open as tabs beside the chat.
- **V2-14** — User should be able to navigate code symbols (go-to-definition style).

## More clients (F24, F26, F27, F28, F29)
- **V2-15** — User should be able to use a desktop app with system tray.
- **V2-16** — User should be able to install the web app as a PWA.
- **V2-17** — User should be able to view and steer agents from native mobile apps.
- **V2-18** — User should be able to answer a needs-you agent from their phone.
- **V2-19** — User should be able to see home-screen widgets (pinned agents, needs-you count).
- **V2-20** — User should be able to get a push notification when an agent needs them.

## Remote access (F32, F33, F34)
- **V2-21** — User should be able to pair a device by scanning a QR code.
- **V2-22** — User should be able to enable same-network (LAN/Tailscale) access with a toggle.
- **V2-23** — User should be able to enable a temporary public tunnel for off-network access.

## Polish & extras (F36, F37, F39, F40, F41)
- **V2-24** — User should be able to customize themes, fonts, and styling with live preview.
- **V2-25** — User should be able to see their Claude plan usage limits.
- **V2-26** — User should be able to install the app with a one-line installer.
- **V2-27** — Developer should be able to run a demo sandbox with sample data.
- **V2-28** — User should be able to let external AI agents drive the app via a published skill.

## Git extras & dashboard (F42 expansion, F5)
- **V2-29** — User should be able to create a pull request from the app.
- **V2-30** — User should be able to see "PR created" as a dashboard status.
- **V2-31** — User should be able to view commit history of a worktree.
- **V2-32** — User should be able to discard changes to a file (with confirmation).
- **V2-33** — User should be able to pull remote changes (when no conflicts).

---

## Summary



| Part | Sections | Stories |
| --- | --- | --- |
| V1 MVP | A–P (16 sections) | **120** (Core 89, Nice-to-have 25, Optional-CLI 6) |
| V2+ backlog | 8 groups | **33** |

**Skill 2.2 check:** Saari stories user-centric hain — koi REST/ACP/SQLite/WebSocket mention nahi. Implementation Step 3+ mein.
**Skill 2.3 check:** Authentication, persistence, errors, empty states — sab cover hai, taaki 2 hafte baad "ye toh socha hi nahi" wala rework na ho.

**Next: Step 3 — Data Models** (entities, fields, relationships — stack-agnostic)
