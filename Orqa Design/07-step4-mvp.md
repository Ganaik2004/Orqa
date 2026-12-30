# Step 4 — MVP Freeze: **Orqa**

**Date:** 2026-12-29 · **Skill reference:** Step 4 "Define Your MVP" — scope control
**Input:** `01-feature-inventory.md`, `05-step2-user-stories.md` · **Goal:** `04-step1-goal.md`

---

## 4.1 MVP ka definition (yaad rahe)

> Application ka **smallest working version** jo apna main purpose solve kar sake — Orqa ka purpose: *parallel Claude agents chalao, browser se steer karo, review karke ship karo.*

## 4.2 Feature Freeze Table — saare 42 features ka final disposition

| ID | Feature | Disposition | Reason |
| --- | --- | --- | --- |
| F1 | Project registration | ✅ **V1** | Bina projects ke kuch nahi |
| F2 | Git worktree per task | ✅ **V1** | Product ki foundation — isolation |
| F3 | Parallel agents | ✅ **V1** | Core value proposition |
| F4 | Multi-session per worktree | ⏳ V3 | V1: 1 worktree = 1 agent; parallelism worktrees se |
| F5 | Unified dashboard | ✅ **V1** | "Kaun needs you" — daily driver ka center |
| F6 | Lifecycle controls | ✅ **V1** | Start/stop/restore ke bina control nahi |
| F7 | Agent messaging | ✅ **V1** | Interaction ka core |
| F8 | Output/transcript | ✅ **V1** | Kaam dekhe bina trust nahi |
| F9 | Persistence (history-resume) | ✅ **V1** | Daily driver restart survive kare; detached-supervisor V3 |
| F10 | Multi-CLI | ✅ **V1 (Claude only)** | Plugin interface ready; aur CLIs V3 |
| F11 | Modes | ⏳ V3 | AGENTS.md (F12) V1 ke liye kaafi |
| F12 | AGENTS.md rules | ✅ **V1** | Sasta, high-value quality boost |
| F13 | Subagents | ⏳ V3 | Advanced orchestration — baad mein |
| F14 | Handoffs/cross-agent | ⏳ V3 | Same |
| F15 | Rich Chat (ACP) | ✅ **V1 BACKBONE** | Ekmatra channel — product ka core |
| F16 | Terminal channel | ❌ **REMOVED** | ACP-only decision (02 doc) |
| F17 | Plain terminal | ❌ **REMOVED** | Same |
| F18 | File tree browser | ⏳ V3 | Diff viewer V1 ke liye kaafi |
| F19 | Diff viewer | ✅ **V1** | "Review from app" — F42 ka partner |
| F20 | Markdown rendering | ⏳ V3 | Reading suite ke saath |
| F21 | Syntax highlighting (full) | ⏳ V3 | V1 diff mein basic line-coloring kaafi (US-077) |
| F22 | LSP navigation | ⏳ V3 | Heavy, editor-level feature |
| F23 | File tabs | ⏳ V3 | Reading suite |
| F24 | Desktop app | ⏳ V3 | Web UI se kaam chalta hai |
| F25 | Browser Web UI | ✅ **V1** | Ekmatra client |
| F26 | PWA install | ⏳ V2 | Web UI ke baad sasta (localhost = secure context) |
| F27 | Mobile apps | ⏳ V3 | Poora alag ecosystem |
| F28 | Widgets | ⏳ V3 | Mobile ke saath |
| F29 | Push alerts | ⏳ V3 | Mobile/remote ke saath |
| F30 | Mobile terminal keys | ❌ **REMOVED** | Terminal hi nahi |
| F31 | CLI | 🔀 **SPLIT** | **V1-basic:** daemon run/status/stop + open + doctor (chalane ke liye waise bhi chahiye). **V2-full:** resource commands, JSON status (US-115–120) |
| F32 | QR pairing | ⏳ V3 | Remote suite |
| F33 | LAN/Tailscale | ⏳ V3 | Remote suite |
| F34 | Cloudflare tunnel | ⏳ V3 | Remote suite |
| F35 | Token auth | ✅ **V1 (basic)** | Local token + loopback; full matrix V3 |
| F36 | Themes | 🔀 V1 basic dark/light toggle (US-104) · custom themes V3 | CSS variables se sasta |
| F37 | Plan usage display | ⏳ V3 | Data source verify karna hai |
| F38 | Doctor | ✅ **V1** | Sasta; debugging bachata hai (terminal-free mein aur zaroori) |
| F39 | Installer + CI builds | ⏳ V3 | Public-release phase; V1 build-from-source |
| F40 | Dev sandbox | ⏳ V2 | Development comfort |
| F41 | Agent skill | ⏳ V3 | Public phase |
| F42 | Basic Git Actions | ✅ **V1** | "Ship from app" — terminal ka replacement |

**V1 count: 16 features** (F31/F36 basic versions ke saath) · **Removed: 3** · **V2: ~4** · **V3: baaki**

## Story-level pruning (25 Nice-to-have mein se)

**V1 mein rahe (16):** US-012 (auto branch name), 013 (base branch), 031 (activity preview), 042 (auto-queue when busy — simple FIFO), 051 (thinking blocks), 052 (plan updates), 056 (timestamps), 069 (version info), 072 (rules indicator), 076 (diff vs base), 094 (fetch), 095 (last commit), 103 (first-run hint), 104 (dark/light), 108 (data-dir info), 114 (app version)

**V2 mein gaye (9):** US-002 (new empty project), 016 (rename worktree), 036 (rename session), 043 (file attach), 053 (attachment render), **060 (always-allow — pehla V2 candidate, daily annoyance)**, 071 (.orqa fallback), 080 (live diff auto-update), 113 (in-app log viewer)

**CLI stories (6):** US-115–120 → V2 (F31-full ke saath)

### Final V1 scope: **105 stories** (89 Core + 16 Nice) · 16 features

## 4.3 Scope Creep se bachne ka guardrail

**Freeze rule:** Aaj ke baad V1 mein **koi naya feature nahi** — sirf bug fixes aur polish. Naya idea aaye toh:

1. Test: *"kya main isse roz use karunga?"* (goal doc ka rule)
2. Haan → V2 backlog mein likho, V1 touch nahi
3. Nahi → V3 ya parking lot

**Parking lot (naye ideas yahan likhenge, V1 mein kabhi nahi):**
- *(abhi khali)*

**Classic temptations jo already reject ho chuke:** "chatbot bhi add kar dete hain", mobile app, subagents, real-time collaboration — sab V3+ ya removed. Yaad rahe: simple notes app mein AI chatbot ghusane wala example tumhare skill 4.3 ka hi hai. 😄

## 4.4 Version Plan

### V1 — MVP (abhi banayenge)
**Core loop:** project add → worktree + agent → parallel dashboard → Rich Chat steer/approve → diff review → stage/commit/push → restart par resume.
**Success criteria:** `04-step1-goal.md` ke 6 points (2–3 agents parallel, needs-you answer, review+ship, resume — sab browser se).

### V2 — Daily Comfort (dogfooding ke dard se pick karenge)
Always-allow permissions (US-060) · renames · file attach · live diff · in-app logs · CLI-full · PWA · new-project creation · .orqa fallback · dev sandbox
**Rule:** V2 tab shuru jab V1 khud roz use ho raha ho. Jo dard sabse zyada, wo pehle.

### V3 — Expansion (public/growth phase)
More CLIs + modes · multi-session · subagents/handoffs · file tree/tabs/markdown/LSP · desktop app · mobile + widgets + push · remote access (QR/LAN/tunnel) · custom themes · usage display · installer + CI releases · PR creation + commit history · agent skill · detached persistence (`session/resume`)

## "Minimum" check — kya V1 aur chhota ho sakta tha?

| Agar hatate | Kya tootta |
| --- | --- |
| F19/F42 (diff+git) | "Ship from app" value prop khatam — terminal-free mein git bahar se = roz ka dard (isliye F42 add hua tha) |
| F9 (resume) | Daily driver har restart par context kho de |
| F38 (doctor) | Terminal-free debugging andha |
| F12 (rules) | Agents ko har baar manually instructions |
| F15→sirf basic chat | Tool calls/permissions invisible = "needs you" adhoora |

**Conclusion:** V1 justified minimum hai — har feature value prop se linked hai, koi "nice lag raha tha" feature nahi. ✅

## Step 4 Output ✅

- Final MVP feature list ✅ (16 features, 105 stories — frozen)
- Postponed features ki list ✅ (V2/V3, reasons ke saath)
- Removed features ✅ (F16/F17/F30)
- Scope-creep guardrail + parking lot ✅

**Next: Step 5 — Wireframes** (pages, layouts, navigation flow — paper-level, koi final UI design nahi)
