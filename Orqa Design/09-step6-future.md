# Step 6 — Future of the Project: **Orqa**

**Date:** 2026-12-29 · **Skill reference:** Step 6 "Understand the Future of Your Project"
**Input:** `04` goal · `05` stories · `06` data models · `07` MVP · `08` UI spec

---

## 6.1 Seedha jawab: Orqa ka future kya hai?

> **Long-term daily-use personal tool**, local-first, jo baad mein public GitHub repo se doosre developers bhi apni-apni machine par chalayenge. **Thousands-of-users SaaS nahi hai.**

Iska matlab "scale" = **ek machine par zyada agents, zyada history, zyada features**. Server par zyada users nahi.

## 6.2 Future planning ke 6 sawaal (skill 6.4)

| Sawaal | Orqa ka answer |
| --- | --- |
| Hobby project? | Nahi sirf hobby. Roz ka kaam isi par chalega, toh reliability chahiye |
| Portfolio project? | Secondary. Public repo hai, toh code readable rahe |
| Real users? | Haan: pehle main, baad mein parallel-agent power-users |
| Thousands of users? | Shared server par kabhi nahi. Har user ka apna instance, apna data |
| Naye features? | Haan, V2/V3 plan already hai (`07`, section 4.4) |
| Long-term maintain? | Haan. Sabse bada kharcha bahar ke changes honge (section 6.6) |

## 6.3 Growth expectations

*Numbers planning ke assumptions hain, measured nahi. Dogfooding ke baad update karo.*

| Cheez | V1 | Design itne tak | Kya karna hai |
| --- | --- | --- | --- |
| Parallel agents | 2–3 | ~10 | Har agent alag process; ek crash doosre ko na giraye. Asli limit RAM aur Claude usage limits |
| Projects / active worktrees | kuch | ~20 / ~50 | Done worktrees saaf karne ki aadat; lists simple rahein |
| Transcript size | chhota | 1–2 GB per saal | `(session_id, seq)` index, pagination (UI spec mein hai) |
| Git repo size | normal | bade repos | Status/diff on-demand, diff cap (UI spec mein hai) |
| Users per instance | 1 | 1 | Accounts/roles ki zarurat nahi |

**Transcript andaza:** 5 sessions/day × 500 events × 2 KB ≈ 5 MB/day. Bade diffs aur tool outputs isse badha sakte hain.

## 6.4 Future features ke liye kahan flexibility chahiye

| Future (V2/V3) | V1 mein bas itna | Abhi build? |
| --- | --- | --- |
| Aur CLIs (Cursor, OpenCode) | Saara Claude-specific code ek adapter interface ke peeche; `cli` field (hai) | Interface haan, doosra adapter nahi |
| Multi-session per worktree | Session alag entity (hai); actions `session_id` se chalein | Nahi |
| Remote access, mobile | Saari logic daemon mein; auth ek hi jagah; UI mein `localhost` hardcode nahi | Nahi |
| Desktop app, PWA | Same web UI reuse | Nahi |
| Detached persistence | Process spawn/kill ek alag module | Nahi |
| PR, pull, commit history | Saare git commands ek git module mein | Nahi |

## 6.5 Overengineering vs underengineering

**Abhi karo (sasta aaj, mehenga baad mein):**
1. **DB schema version + migrations.** Daily tool ka purana data har update survive kare.
2. **Migration se pehle DB backup.**
3. **Startup cleanup:** daemon restart par purani live state theek karo (section 6.7, point 2).
4. **Adapter version pin karo**, upgrade soch-samajh kar.
5. **Core paths ke tests:** worktree lifecycle, ACP session, restore, git ops (goal doc).

**Mat karo:** user accounts, cloud sync, microservices, alag DB server, message queue, Kubernetes, plugin marketplace.

## 6.6 Bahar ke risks (ye Orqa ke control mein nahi)

### Risk 1: Claude subscription login ki policy — sabse bada ⚠️

- Claude Code ka legal page kehta hai ki third-party developers Claude.ai login offer nahi kar sakte, aur users ki taraf se subscription credentials par requests route nahi kar sakte. Developers ko API key use karne ko bola gaya hai (Agent SDK wale bhi).
  Source: https://code.claude.com/docs/en/legal-and-compliance
- Help center ke mutabiq abhi third-party app usage subscription limits se hi katta hai.
  Source: https://support.claude.com/en/articles/15036540-use-the-claude-agent-sdk-with-your-claude-plan
- Orqa tumhara hi installed Claude Code aur login use karta hai (US-066), par Claude ka ACP adapter Agent SDK par bana hai. **Isliye Orqa is rule mein kahan aata hai, ye clear nahi hai.** Ye legal advice nahi hai.

**Plan:**
- Auth mode config rakho: existing login **ya** API key (API key = usage ke hisaab se alag bill).
- Doctor ka auth check dono ko maane.
- Public release se pehle current terms padho, zarurat ho toh Anthropic se poochho.

### Risk 2: Purane sessions resume na hona

Claude Code by default apne session transcripts **30 din** baad delete karta hai (`cleanupPeriodDays` setting). Tab `session/load` fail ho sakta hai, chahe Orqa mein history dikh rahi ho (US-061/062 par asar).

**Plan:** restore-fail message mein ye reason batao. Setting badalna user ka decision hai, Orqa chupchaap na badle. Orqa ka display record phir bhi readable rahega (`06`, section 3.4.1).

### Baaki risks

| Risk | Bachav |
| --- | --- |
| ACP / adapter / Claude CLI update se kuch toot jaye | Version pin, adapter interface, unknown event ke liye fallback card |
| `session/load` doosri CLI mein na ho | Apna display record (already planned) |
| Zyada parallel agents = usage limit jaldi khatam | Limit error chat mein saaf dikhao (US-057) |

## 6.7 Purane docs mein gaps (Step 7 se pehle fix karo)

1. **Streaming vs dedupe.** UI spec (§8.2, D19) kehta hai same `seq` par message update hoga; D23 kehta hai seen `seq` ignore karo. Aise mein baad ke chunks gayab ho sakte hain. Data model "append-only" bhi kehta hai, jabki tool call status aur plan update hote hain.
   **Proposal:** har message / tool call ki ek row, final hone tak update ho, saath mein `rev` number. UI `seq` + `rev` se dedupe kare.
2. **Restart ke baad stale state.** Daemon ke saath adapter bhi mar jata hai, toh pending permission ka jawab diya hi nahi ja sakta, par UI spec use dobara dikhata hai.
   **Proposal:** startup par live sessions → `exited`, pending permissions → naya status `expired`, queued messages → `failed` (Retry ke saath).
3. **Tech stack pehle hi likha hai.** UI spec React, SQLite waghera maan kar chalta hai. Step 8 tak ise **proposal** samjho.
4. **Installer ka version.** Goal doc V2 kehta hai, MVP doc V3. Proposal: MVP doc (baad wala) maano, V3.
5. **Feature count.** MVP doc "16 features (F31/F36 ke saath)" kehta hai; table ke hisaab se 16 full + F31, F36 ke basic versions = 18 rows.

## Step 6 Output ✅

- **Expected future:** long-term personal daily tool, baad mein public repo; har user ka apna instance
- **Growth:** agents, history aur features badhenge; users per instance 1 hi
- **Required flexibility:** agent adapter, auth mode, DB migrations, git module, thin client
- **Open decision:** public release aur auth ka tareeqa (Risk 1)

**Next: Step 7 — Core Components & Architecture**
