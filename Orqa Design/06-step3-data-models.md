# Step 3 — Data Models: **Orqa**

**Date:** 2026-12-29 · **Skill reference:** Step 3 "Define Your Data Models" (stack-agnostic)
**Input:** `05-step2-user-stories.md` (120 V1 stories) · **Goal:** `04-step1-goal.md`

---

## 3.1 Pehla question: application ko kaunsa data store karna padega?

Saari stories scan karne ke baad, Orqa ko **apna** ye data yaad rakhna hai:

1. Kaunse **projects** registered hain (naam, path)
2. Har project ke **worktrees** (branch, base branch, folder, done/active)
3. Har worktree ke **agent sessions** (status, resume-ID, process)
4. Har session ki **chat history** (messages, tool calls, errors — transcript)
5. **Pending permissions** (kaunsa agent tumhara wait kar raha hai)
6. **Settings** (theme, preferences)

**Important:** Git ka data (files, diffs, commits) aur Claude ka data (login, conversation memory) hum store **nahi** karenge — wo un systems ka apna data hai (section 3.4).

## 3.2 Entities aur fields (logical model — koi SQL/types nahi, wo Step 8 mein)

### Entity 1: PROJECT
| Field | Kya hai |
| --- | --- |
| `project_id` | Unique ID (PK) |
| `name` | Project ka naam (US-003) |
| `repo_path` | Git repo ka folder path — **unique** (US-009: duplicate nahi) |
| `created_at` | Kab register hua |

### Entity 2: WORKTREE
| Field | Kya hai |
| --- | --- |
| `worktree_id` | Unique ID (PK) — human-readable, monotonic (jaise `orqa-12`), **kabhi reuse nahi** |
| `project_id` | FK → Project (kis project ka hai) |
| `name` | Display naam, rename ho sakta (US-016) |
| `branch` | Is worktree ki branch (US-011) |
| `base_branch` | Kis branch se bana (US-013, diff-vs-base US-076) |
| `path` | Worktree folder ka path |
| `status` | `active` / `done` (US-017) |
| `created_at` | Kab bana |

*Delete (US-018) = git cleanup + record remove. Uncommitted-changes warning (US-019) git se live check hota hai, store nahi hota.*

### Entity 3: AGENT_SESSION
| Field | Kya hai |
| --- | --- |
| `session_id` | Unique ID (PK) |
| `worktree_id` | FK → Worktree |
| `name` | Rename ho sakta (US-036) |
| `cli` | V1 mein hamesha `claude` — future CLIs ke liye field abhi se (V2-04) |
| `status` | `not_started` / `working` / `idle` / `waiting_for_human` / `done` / `exited` (US-025) |
| `acp_session_id` | **Agent-side session ID — F9 resume ki jaan** (US-061/062). Nullable: jab tak agent start na ho |
| `pid` | Adapter process ka ID (terminate/orphan-cleanup ke liye). Nullable |
| `rules_source` | Kaunsi rules file inject hui (US-072 indicator). Nullable |
| `exit_reason` | Kyun mara — crash/error/user (US-063/064 clear messages). Nullable |
| `created_at`, `updated_at`, `last_activity_at` | Timestamps |

### Entity 4: CHAT_EVENT (transcript ka **display record** — agent memory NAHI)
| Field | Kya hai |
| --- | --- |
| `event_id` | Unique ID (PK) |
| `session_id` | FK → AgentSession |
| `seq` | Per-session order number (history sahi order mein — US-055) |
| `type` | `user_message` / `agent_message` / `tool_call` / `thinking` / `plan` / `permission` / `error` / `system` |
| `content` | Structured data (text, tool details, diff, error — jo bhi event ka payload hai) |
| `delivery_state` | Sirf user messages ke liye: `queued` / `sent` / `failed` (US-042 queue, US-045 fail). Nullable |
| `created_at` | Timestamp (US-056) |

**Design note:** ACP events alag-alag type ke hote hain — isliye 10 alag tables banane ki jagah **ek events table + type + structured content**. UI isse render karta hai; agent ka "current activity preview" (US-031) bhi latest event se derive hota hai.

**Ownership note:** Ye agent ki conversation memory **nahi** hai — wo Claude ke paas hai (resume protocol se hota hai). Ye sirf **"user ne kya dekha" ka record** hai. Full rule: section 3.4.1.

### Entity 5: PERMISSION_REQUEST
| Field | Kya hai |
| --- | --- |
| `permission_id` | Unique ID (PK) |
| `session_id` | FK → AgentSession |
| `request` | Structured: agent kya karna chahta hai (US-058 details) |
| `status` | `pending` / `approved` / `denied` (US-059) |
| `created_at`, `resolved_at` | Kab aaya, kab answer hua. `resolved_at` nullable |

**Kyun alag entity?** "Needs you" count (US-027) = pending permissions ka simple query. Dashboard ko poora transcript scan nahi karna padta. Transcript mein bhi event log hota hai (display ke liye) — ye table **actionable index** hai.

*Optional [N]:* US-060 "always allow" ke liye chhoti **PERMISSION_RULE** entity (scope, tool pattern, decision) — nice-to-have, abhi skip kar sakte hain.

### Entity 6: SETTINGS
| Field | Kya hai |
| --- | --- |
| `key` | Setting ka naam (PK) — jaise `theme` |
| `value` | Value (US-104 dark/light, US-108 data-dir info, future prefs) |

*Key-value design: nayi setting add karne par schema change nahi.*

## 3.3 Relationships + diagram

- **Project → Worktree:** One-to-Many (ek project, kai worktrees)
- **Worktree → AgentSession:** One-to-Many **schema mein**, par **V1 rule: max 1 active agent session per worktree** (V2 multi-session ke liye schema ready)
- **AgentSession → ChatEvent:** One-to-Many
- **AgentSession → PermissionRequest:** One-to-Many
- **Settings:** standalone

```
PROJECT
  project_id (PK) · name · repo_path (unique)
      │ 1
      │ N
WORKTREE
  worktree_id (PK) · project_id (FK) · branch · base_branch · status
      │ 1
      │ N   ← V1 mein max 1 active agent
AGENT_SESSION
  session_id (PK) · worktree_id (FK) · status · acp_session_id · pid
      │ 1
      ├─────────────────────┐
      │ N                   │ N
CHAT_EVENT            PERMISSION_REQUEST
  event_id (PK)         permission_id (PK)
  session_id (FK)       session_id (FK)
  seq · type · content  request · status

SETTINGS  (standalone key-value)
```

## 3.4 Kya DB mein NAHI jayega — data ownership (bahut important concept)

| Data | Source of truth | Orqa DB mein? |
| --- | --- | --- |
| Projects / worktrees / sessions metadata | **Orqa** | ✅ Haan |
| Transcript ka **display record** (jo user ne dekha) + pending permissions | **Orqa** | ✅ Haan — display data, agent memory nahi (3.4.1) |
| Settings | **Orqa** | ✅ Haan |
| Files, diffs, commits, branches, staging | **Git** | ❌ Live query (F19/F42 git se poochta hai) |
| Agent ki conversation **memory/context** (model ko kya yaad hai) | **Claude CLI** (khud apni disk par save karta hai) | ❌ Sirf `acp_session_id` store — resume hamesha protocol se |
| Claude login / auth | **Claude CLI** | ❌ Doctor sirf check karta hai |
| AGENTS.md rules | **Repo file** | ❌ Spawn par read; sirf `rules_source` note |
| Daemon port / pid / master token | **Runtime** (memory/config file) | ❌ Master token **kabhi disk par nahi** |
| Doctor results, logs | **On-demand compute / log files** | ❌ |

**Principle:** jo data kisi aur system ka hai, usse duplicate mat karo — usse **query** karo. Duplication = stale data + sync bugs.

### 3.4.1 Transcript: agent memory vs display record (important clarification)

Do **alag cheezein** hain, do alag owners:

| | Agent memory (context) | Orqa display record (CHAT_EVENT) |
| --- | --- | --- |
| Kya hai | Model ko conversation ka kya yaad hai | User ne screen par kya dekha |
| Source of truth | Claude CLI (apni disk par save karta hai) | Orqa DB |
| Kaise use hota | Resume: `acp_session_id` → `session/load` | History kholna, scroll, preview |
| Hum store karte? | ❌ **Nahi** | ✅ Haan (append-only) |

**V1 rules (divergence se bachne ke liye):**
1. **Live session:** har ACP event → CHAT_EVENT mein append + render.
2. **Session kholna:** DB se padho — instant, koi process spawn nahi.
3. **Restore:** protocol se `session/load` → agent ka context wapas. Replay ke events **dobara append nahi** (dedupe); sirf agar local log missing ho toh replay se rebuild.
4. **Load fail:** transcript phir bhi readable (US-064) — "restore nahi ho sakta" message ke saath.
5. Hum apna store **kabhi agent ko wapas feed nahi karte** — context hamesha agent ka apna. Agent compaction karke context chhota kar de, tab bhi display record wahi rahega jo user ne dekha tha.

**Kyun store karna zaroori hai (sirf protocol se kyun nahi):**
- Exited/unrestorable sessions ki history bhi dikhni chahiye (US-055/064) — agent mar gaya toh replay kisse karoge?
- Queued/failed messages (US-042/045) aur adapter errors (US-057) **agent ki history mein exist hi nahi karte** — wo Orqa-side events hain.
- History kholne ke liye har baar adapter spawn + full replay = slow; dashboard preview (US-031) bhi stored data se instant.
- `loadSession` **optional capability** hai — future CLIs mein na ho toh history hamesha ke liye gayab.
- Original repo bhi transcripts store karta tha (`session-data/` files) — isi wajah se.

## 3.5 Story → Model traceability (coverage check)

| Story | Kaunsa field/entity support karta hai |
| --- | --- |
| US-009 duplicate repo | `Project.repo_path` unique |
| US-013 base branch choose | `Worktree.base_branch` |
| US-025/027 status + needs-you count | `AgentSession.status` + `PermissionRequest.status=pending` |
| US-042/045 queue / send-fail | `ChatEvent.delivery_state` |
| US-055/056 history + timestamps | `ChatEvent.seq` + `created_at` |
| US-061/062 restart par conversation wapas | `AgentSession.acp_session_id` |
| US-063/064 restore vs manual, clear error | `AgentSession.status=exited` + `exit_reason` + `acp_session_id` present? |
| US-072 rules indicator | `AgentSession.rules_source` |
| US-104 theme | `Settings.theme` |
| K/L sections (diff/git) | **Koi entity nahi** — git live (3.4) ✅ |

**Saari 120 stories ka data support exist karta hai.** Koi story bina data ke adhoori nahi.

## 3.6 Future-proof decisions (abhi se, bina overengineering)

1. **Session alag entity** (worktree mein merge nahi kiya) → V2 multi-session (V2-01) bina restructure ke.
2. **`cli` field** → V2 mein Cursor/OpenCode add karna = naya value, naya schema nahi (V2-04).
3. **`acp_session_id` abhi se** → agar ye field baad mein yaad aata, F9 resume ke liye redesign karna padta.
4. **Settings key-value** → nayi preferences bina migration.
5. **Stack-agnostic:** ye logical model PostgreSQL tables ya MongoDB collections — dono mein map ho sakta hai. **Database choice Step 8 mein** (skill 3.4).

## 3.7 Why before coding (skill 3.5, Orqa example)

Agar hum coding start kar dete aur 2 hafte baad yaad aata ki "resume ke liye agent-side session ID chahiye" — toh sessions table alter karni padti, purane sessions resume nahi ho paate. Abhi 5 minute mein field add ho gaya. **Paper cheap, code expensive.** ✅

## Step 3 Output ✅

- Entities ki list ✅ (6 core + 1 optional)
- Har entity ke fields ✅
- Relationships ✅ (sab One-to-Many + FKs)
- High-level diagram ✅
- Data ownership boundaries ✅ (git/Claude/runtime ka data DB mein nahi)

**Next: Step 4 — MVP freeze** (V1 feature list final + V2/V3 version plan)
