---
name: deterministic-gates
description: Turn recurring engineering mistakes (2+ hits of the same failure class) into fast, deterministic pre-push, pre-merge, or CI verification gates instead of adding more prose rules.
---

# Deterministic Gates

Prose instructions reduce mistakes sometimes; automated checks prevent them every time.

## When to Trigger

Apply this workflow whenever a failure class happens **twice** across commits, PRs, or deployments—for example:
- Secret, token, or absolute-path leaks
- Build or release crash on launch
- Schema, parser, or serialization drift
- Flaky or host-coupled unit tests passing locally and failing in CI
- Accidental bytecode/temp-file commits breaking merges

## Procedure

1. **Isolate the invariant** in one sentence (what must always be true before code ships).
2. **Write the smallest fast check** (<10 seconds locally, zero network calls if possible) returning exit code `0` on pass and non-zero with exact `file:line` diagnostics on failure.
3. **Wire it into the single entry point** (`gates/verify.py` or `agent-kit.verify.json`) so `.githooks/pre-push` and CI execute it identically for every harness and engineer.
4. **Prove the gate catches the bug** by writing one focused negative unit test (fails without fix, passes with fix).
5. **Trim redundant prose** from `AGENTS.md` once the automated check owns the invariant.
