---
name: retro-to-gate
description: Closed-loop retrospective that mines recent git history, recurring fix commits, and instruction-file bloat to convert repeated mistakes into fast deterministic gates and delete redundant prose.
---

# Retro-to-Gate (Closed-Loop Self-Improvement)

Every repeated bug or agent correction is a missing deterministic check. Use this workflow weekly or after any rough debugging session to harden the repo while keeping instructions lean.

## Procedure

1. **Mine recurring failure patterns automatically:**
   ```bash
   python3 gates/retro_mine.py --root . --limit 100
   ```
   Inspect:
   - **Hot fix-churn files** (touched by 2+ `fix`/`revert`/`bug`/`hotfix` commits).
   - **Repeated failure themes** (build/CI breaks, parser mismatches, test flakiness, leaked artifacts, merge stalls).
   - **Prose bloat** (`AGENTS.md` / `CLAUDE.md` nearing or exceeding the 150-line budget).
2. **Pick the top 1–2 recurring classes** and convert each into code:
   - Prefer **types / schema validation / compiler flags** first.
   - Next, add a fast **<10 s deterministic check** in `gates/` or `agent-kit.verify.json` (plus a negative unit test proving it catches the failure).
   - Never add a new prose rule if a linter, test, or hook can enforce it automatically.
3. **Prune obsolete prose:** Remove any manual reminder in `AGENTS.md` or runbooks that is now enforced deterministically by `make verify`.
4. **Verify:** Run `make verify` and confirm the new gate passes cleanly on `main`.
