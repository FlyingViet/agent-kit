---
name: proof-based-review
description: Adversarial code and diff review that attacks changes across correctness, security, concurrency, and parity—keeping only findings proven by actually executing a test, command, or concrete failure trace.
---

# Proof-Based Adversarial Review

Review noise kills velocity. Never flood a PR with speculative "might fail if..." comments. Every reported blocker must be **proven by execution or an exact, indisputable broken invariant**.

## Procedure

1. **Scope the diff cleanly:** Inspect `git diff origin/main...HEAD` (or staged changes) and identify modified boundaries (inputs, state transitions, auth checks, serialization, concurrency, error paths).
2. **Run adversarial passes** (in parallel across specialist roles or multiple models if your harness supports it):
   - **Correctness & edge cases:** boundary inputs, empty/null states, partial failure recovery, idempotency.
   - **Security & privacy:** authz/authn gaps, injection, path traversal, secret leaks (`gates/secret_scan.py`).
   - **Concurrency & lifecycle:** race conditions, deadlocks, resource leaks, stale caches, host-state leakage in tests.
   - **Performance & parity:** O(N^2) regressions, accidental blocking I/O, client/backend contract drift.
3. **Prove every candidate finding before reporting:**
   - Write and run a minimal failing test, CLI repro command, or type/lint check demonstrating the bug.
   - **Discard** any candidate that cannot be reproduced or traced to a concrete, reachable failure path.
4. **Emit a sharp verdict:**
   - Start with **GO** or **NO-GO**.
   - List proven blockers only: `file:line`, exact reproduction command + observed failure output, and minimal fix.
   - Do not include formatting or subjective style nits.
