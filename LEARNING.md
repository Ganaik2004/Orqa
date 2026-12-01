# Learning log: orqa

## Learner profile
- Level ratings (0-4): Python basics 2, Python advanced 1, SQL 2, Git 2, Terminal 1, tmux 1, HTTP 1, Testing 2, Packaging 1, Debugging 1 (assumed — general intake not completed)
- OS / Python / tmux / agent CLIs: Windows (win32); Python version unknown; tmux unknown; agent CLIs unknown
- Time per day / target date: not stated
- Goal: not stated
- Preferences and rules: none stated

## Progress
- Current phase: P2
- Current unit: P2-K1
- Last update: 2026-11-29

## Phase topic ratings (asked at the start of each phase, 0-4)
### Phase 2
- All 13 topics: 2 (used it a little)
- Wants slower: none stated
- Wants to try writing: none stated

## Phase roadmaps
### Phase 2 - Worktrees + ID scheme   (status: in progress)
| ID | Unit | Type | Status | Commit |
|----|------|------|--------|--------|
| P2-K1 | git worktrees | K | not started | - |
| P2-K2 | SQLite FK/CASCADE/indexes/UPSERT | K | not started | - |
| P2-K3 | monotonic ids + atomic reserve | K | not started | - |
| P2-K4 | pathlib + safe subprocess | K | not started | - |
| P2-K5 | regex in Python (re) | K | not started | - |
| P2-K6 | slugify_prompt heuristic | K | not started | - |
| P2-K7 | typer commands + exit codes | K | not started | - |
| P2-K8 | pytest tmp_path + temp git repo | K | not started | - |
| P2-K9 | pydantic camelCase aliasing | K | not started | - |
| P2-C1 | worktrees table + type + store CRUD | C | not started | - |
| P2-C2 | branch_validator.py | C | not started | - |
| P2-C3 | naming.py (slugify_prompt) | C | not started | - |
| P2-C4 | worktree_service.py (reserve+create) | C | not started | - |
| P2-C5 | cli/worktree.py (6 commands) | C | not started | - |
| P2-P1 | production + edge cases | P | not started | - |
| P2-R1 | phase review | R | not started | - |

## Quiz scores and weak spots
- (none yet)

## Open doubts / topics to revisit
- Project id scheme (PLAN §12 UUID vs phase-1 slug) — unresolved
- `--mode` optional in P2, required P4 onward
- `done` without sessions — worktree part only in P2
- `_now_iso()` returns epoch millis; needs `.000Z` + separate `now_ms()`
