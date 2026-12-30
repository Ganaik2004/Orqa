# Step 1 — Goal Document: **Orqa**

**Date:** 2026-12-29 · **Status:** LOCKED (user-confirmed)
**Skill reference:** Step 1 "Start With Your Goal" — 3 questions + objective document
**Working name:** **Orqa** (user-chosen; baad mein badal sakte hain)

---

## One-line objective

> **Orqa** ek local-first, ACP-native orchestrator hai jo meri machine par multiple Claude Code agents ko parallel chalata hai — har task apne git worktree mein — aur main browser se unhe steer, review aur ship kar sakta hoon, bina terminal khole.

## 1.1 Why am I making this project?

**Primary reason: Personal daily-use tool.** (user answer: "Khud daily use karne ke liye")

- Main hi primary user hoon — mera parallel-agent workflow solve karna hai.
- Reliability chahiye (roz use hoga), par enterprise-grade testing/process nahi.
- Learning saath mein hogi (daemon design, ACP protocol, git internals) — par learning primary goal nahi, **tool primary hai**.
- Working pattern: *khud ke liye banao → roz use karo (dogfood) → toota toh turant fix karo.*

## 1.2 Who is this project for?

**Primary user:** Main — ek developer jo parallel AI coding agents chalata hai.
**Secondary audience:** Developers jo parallel AI agents use karte hain (Claude Code / Cursor power-users) — public GitHub repo ke through. (user answer)

- Pattern: *scratch-my-own-itch → dogfood → share publicly.*
- Implications:
  - Code readable + maintainable hoga (log padhenge), README decent hoga.
  - **Local-first hi rahega** — har user apni machine par apna instance chalayega. Multi-user accounts, cloud, teams — kuch nahi.
  - Public polish (installer, release CI) tab aayega jab tool khud stable use ho raha ho.

## 1.3 What makes it valuable?

**Unique value: ACP-native, terminal-free design.** (user answer)

| Terminal-era tools (original samet) | Orqa (ACP-native) |
| --- | --- |
| tmux + PTY dependency | Sirf subprocess + ACP — ek dependency kam, cross-platform easier |
| Status screen-scraping / polling se | Structured events se — **reliable "needs you"** |
| Input keystroke hacks (`send-keys`) | Proper prompt / cancel / queue API |
| Raw terminal hi escape hatch | Structured chat + diff review + **git buttons (F42)** |

- Original vibe-station se position: **chhota, halka, protocol-first** — "kam features, par jo hain wo protocol-native aur reliable."
- Market mein compete nahi karna — pehle meri daily problem solve kare, phir same problem wale devs ke kaam aaye.

## Goal ka impact baaki decisions par (skill ki table, Orqa par applied)

| Decision | Orqa ka answer | Kyun (goal se) |
| --- | --- | --- |
| **Tech stack** | Simple + familiar + deployable; single daemon + web UI | Personal tool — microservices = overengineering |
| **Features** | Frozen MVP list (`01-feature-inventory.md`) | Scope creep personal projects ka #1 killer |
| **Code quality** | Clean, readable, modular — public-repo worthy | Power-users code padhenge; enterprise ceremony nahi |
| **Testing** | Core paths tested: worktree lifecycle, ACP sessions, git ops | Roz ka tool tootna nahi chahiye; exhaustive E2E V2 |
| **Architecture** | Modular monolith daemon + thin browser client; ACP plugin interface | Simple rahe, par future CLIs add ho sakein |
| **Deployment** | V1: build from source, meri machine. V2: installer (public audience ke liye) | Personal-first; distribution baad mein |
| **Security** | Local token auth, loopback-only default | Single-user local tool; public repo par safe defaults |

## V1 Success Criteria — kab kahenge "ban gaya" ✅

Ek din ke real workflow mein ye sab ho sake:

1. Main apne repo par **2–3 Claude Code agents parallel** chala sakun (alag worktrees/branches).
2. Dashboard par dekh sakun kaun **working** hai, kaun **needs you**.
3. Needs-you agent ko browser se Rich Chat mein jawab de sakun (permission approvals sahit).
4. Agent ka kaam **diff mein review** karke **stage → commit → push** kar sakun (F19 + F42).
5. Daemon restart ke baad **conversations wapas** aa jayen (`session/load`).
6. Ye sab **bina terminal khole** (exception: one-time `claude` login + git auth setup).

## Guardrails — goal ke against drift rokne ke liye

- Naya feature idea aaye → pehle poocho: *"kya main isse roz use karunga?"* Nahi → V2 backlog.
- Mobile / desktop / subagents ka temptation → already V2 backlog, wahi rahega.
- "Public release ready" polish (installer, CI releases, extensive tests) → baad mein, dogfooding ke baad.

## Step 1 Output ✅

- **Project purpose** ✅ — personal daily-driver parallel-agent orchestrator
- **Target users** ✅ — main + parallel-agent power-users (public repo)
- **Main value proposition** ✅ — ACP-native terminal-free: reliable status, structured chat, review & ship UI

**Next: Step 2 — User Stories** (MVP features ko 10–20 user stories mein convert karna)
