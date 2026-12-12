---
name: stateless-handoffs
description: Write self-contained task briefs, PR descriptions, and parallel worktree specs with exact paths, resource constraints, and machine-verifiable DONE WHEN exit criteria.
---

# Stateless Handoffs & Safe Parallelism

Subagents, teammates, and future sessions cannot see your current chat history. Every brief or PR must stand completely on its own.

## Required Brief Structure

1. **Goal:** One concrete outcome sentence.
2. **Context:** Exact repo paths, commit SHAs, symbols, error logs, and prior decisions. Never write "as discussed above" or "see earlier chat."
3. **Constraints:** Non-negotiable boundaries (allowed files/modules, shared-resource locks, backwards compatibility, security/privacy rules).
4. **Done When:** Numbered, machine-verifiable checks (exact command + expected exit/metric, test count, or live API/build verification).

## Parallel Worktree Rules

- Only run parallel branches/agents when file scopes are **strictly disjoint**.
- Keep mutable shared hardware or environments (shared staging DBs, GPUs, physical devices, release pipelines) **single-owner**.
- Validate PR/handoff markdown with `python3 gates/done_when_check.py <file>` before handing off.
