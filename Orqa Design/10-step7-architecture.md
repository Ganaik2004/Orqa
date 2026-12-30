# Step 7 — Core Components & Architecture: **Orqa**

**Date:** 2026-12-29 · **Skill reference:** Step 7 "Identify the Core Components and Architecture"
**Input:** `04`–`09` docs + **vibe-station** source (parent product, reference only)

> Orqa, vibe-station ka **focused sub-product** hai: sirf Claude, sirf ACP, koi terminal nahi.
> Is step mein language/framework choose **nahi** kar rahe. Wo Step 8 hai.

---

## 7.1 Application type

**Local web application:** browser UI + ek long-running local daemon + embedded local database. Ek user, ek machine, loopback only.

## 7.2 High-level architecture (modular monolith)

```mermaid
flowchart TB
  UI["Web UI (thin client)"]
  CLI["orqa CLI - basic: daemon run/status/stop, open, doctor"]
  subgraph D["Orqa Daemon - ek process"]
    API["API layer: REST + WebSocket + auth/origin gate"]
    PS["Project & Worktree service"]
    SM["Session manager: status, queue, watchdog"]
    PB["Permission broker"]
    EP["Event pipeline: normalize, save, broadcast"]
    AA["Agent adapter interface - Claude"]
    GS["Git service"]
    ST["Store"]
    OPS["Doctor + startup recovery"]
  end
  DB[("Local DB")]
  ACP["Claude ACP adapter - 1 process per session"]
  CC["Claude Code CLI"]
  GIT["git + worktrees + remote"]

  UI <--> API
  CLI --> API
  API --> PS & SM & PB & GS & OPS
  PS --> GS
  PS --> SM
  SM --> AA
  AA <-->|"ACP over stdio"| ACP
  ACP --> CC
  AA --> EP
  AA --> PB
  PB --> EP
  EP --> ST
  EP --> API
  PS --> ST
  ST --> DB
  GS --> GIT
  CC --> GIT
```

## 7.3 Components aur unki zimmedari

| Component | Zimmedari | Stories |
| --- | --- | --- |
| **Web UI** | Sirf dikhana aur actions bhejna. Koi business logic nahi | M, D, G |
| **CLI (basic)** | Daemon chalana, UI kholna, doctor | F31-basic |
| **API layer** | Validation, auth, REST, live events | M, N |
| **Project & Worktree service** | Register, create, done, delete. Multi-step kaam fail ho toh cleanup | A, B |
| **Session manager** | Status ka **ek hi writer**; per-session FIFO queue; spawn/stop/restore; watchdog | C, E, F, H |
| **Agent adapter interface** | Launch, ACP baat-cheet, Claude-specific cheezein **sirf yahin** | I, J |
| **Permission broker** | Request save karo, user ka wait karo, jawab agent ko do | G (US-058/059) |
| **Event pipeline** | ACP update → Orqa event → DB → WebSocket (isi order mein) | G, H |
| **Git service** | Saare git commands; per-worktree ek time par ek mutation | K, L |
| **Store** | Schema, migrations, queries. DB sirf yahi chhuta hai | Data models |
| **Doctor + recovery** | Environment checks; boot par stale state theek karna | O, H |

**Dependency rules:** UI → API only. Git commands sirf Git service mein. DB sirf Store se. Core modules mein `if cli == claude` kahin nahi.

## 7.4 Teen important flows

**A. Worktree banana:** validate → `git worktree add` → DB records → adapter spawn → `session/new` → permission mode set → prompt. Agent spawn fail ho toh worktree rahe, session `exited` with reason.

**B. Permission:** agent `session/request_permission` → broker DB mein `pending` → status `waiting_for_human` → UI Approve/Deny → **Approve = allow once, Deny = reject once**. Orqa kabhi "allow always" select nahi karta. Stop dabane par pending request `cancelled` jawab ke saath band ho.

**C. Daemon restart:** lock lo → purane adapter processes identity verify karke band karo → live sessions `exited` → pending permissions `expired` → queued messages `failed` → UI reconnect → user **Restore** → `session/load`. Replay ke events dobara save nahi.

## 7.5 vibe-station se kya seekhna hai

### ⚠️ Sabse important: permission flow copy **mat** karo

vibe-station har permission request ko **auto-approve** karta hai, aur "allow always" option ko pehle chunta hai (`rust/vst-agents/src/acp_connection.rs`). Orqa ka browser approval **naya kaam** hai; wahan se ready-made nahi milega.

Dusri baat: Claude adapter (vibe-station mein pinned `0.70.0`) permission mode tumhari Claude settings (`permissions.defaultMode`) se leta hai. **Orqa ko har `session/new` aur `session/load` ke baad mode `default` set karna chahiye.** Settings ke existing allow rules phir bhi bina pooche chalenge. Ye Step 9 ki sabse pehli spike honi chahiye.

### Le lo (ideas)

| Lesson | Orqa mein |
| --- | --- |
| Ek stateful daemon, thin clients | Same |
| CLI-specific code sirf plugin mein | Adapter interface |
| Ek session = ek adapter process, har turn par naya nahi | Stop = `session/cancel`, process zinda |
| `session/prompt` kabhi return na ho toh UI hamesha "working" | Watchdog: 10 min koi update nahi aur koi open tool call nahi → cancel. **Permission wait ke time watchdog aur idle timeout pause** |
| Claude turn khatam hone ke baad bhi updates bhej sakta hai | Unhe save aur dikhao; status machine mein ye case test karo |
| Daemon ka PATH shell se alag (nvm waghera) | User ka PATH capture karo, spawn se pehle binary check |
| Boot recovery, PID verify karke hi kill | Startup recovery |
| SQLite WAL mode | Step 8 mein DB SQLite ho toh |
| Loopback par bhi token + Origin check | 7.6 |

### Mat lo

tmux/PTY, Terminal↔Chat toggle, modes, subagents, auto-title/PR poller, LSP, file browser, tunnel/QR/mobile, desktop shell. vibe-station client terminal capability bhi advertise karta hai; adapter `0.70.0` mein uska use nahi dikha, toh Orqa use **off** rakhe (spike mein confirm).

**Code copy karo toh:** vibe-station Apache 2.0 hai. License aur notices saath rakho, badli hui files mark karo.

## 7.6 Security boundary

Orqa agents se commands chalwata hai, isliye "localhost hai" kaafi nahi: browser mein khuli koi bhi website localhost ko request bhej sakti hai.

1. Sirf `127.0.0.1` par bind.
2. Har API aur WebSocket request authenticated; `Origin` aur `Host` check.
3. `orqa open` one-time code deta hai → browser session cookie. Login form nahi.
4. CLI ke liye scoped token, owner-only file permission. Master token memory mein.
5. Agent process ke env mein daemon token ya URL **mat** do.

**Limit:** agent tumhare hi user account se chalta hai, toh ye sandbox nahi hai. Approval hi main control hai.

## 7.7 Pehle ke docs mein changes (proposed)

| Doc | Change |
| --- | --- |
| `06` | `PermissionRequest.status` mein `expired`; `ChatEvent` mein `rev` (in-place updates ke liye) |
| `08` | Dedupe `seq` + `rev` se; expired permission card; agent khud kaam shuru kare toh `idle → working` |

## Step 7 Output ✅

- **Application type:** local web app (browser + daemon + local DB)
- **Core components:** section 7.3
- **Architecture:** modular monolith, adapter interface, thin client
- **Interactions:** section 7.4

**Step 8 se pehle decide karna:** daemon ki language. vibe-station Rust mein hai; UI spec React UI maanta hai; Claude adapter Node program hai. Code reuse chahiye ya apni familiarity, ye tumhara call hai.

**Next: Step 8 — Tech Stack**
