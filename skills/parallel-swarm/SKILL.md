---
name: parallel-swarm
description: Run safe multi-agent parallelism using two proven git-worktree recipes—Swarm (disjoint fan-out/fan-in slicing) and Arena (competing prototypes scored by the same benchmark/test harness).
---

# Parallel Swarm & Arena Recipes

Parallelism speeds up independent work and destroys velocity when workers collide on shared files or hardware. Pick the right pattern before spawning subagents or worktrees.

## Pattern A: Swarm (Fan-Out / Fan-In for Large Scoped Work)

Use when a task decomposes cleanly into 2–5 independent slices (e.g., separate services, UI clients, independent test suites, or disjoint modules).

1. **Lock shared contracts first** on the base branch (types, API schemas, interface signatures) so workers cannot invent incompatible shapes.
2. **Partition strict, disjoint file ownership:** No two workers may edit the same file. Write explicit allowed/forbidden paths into each worker's stateless brief (`stateless-handoffs`).
3. **Isolate in `git worktree` branches** (one branch per slice) and keep shared mutable resources (GPUs, physical devices, staging DBs, release lanes) single-owner.
4. **Verify each slice independently** (`make verify`) before merging back in order, then run full integration verification once merged.

## Pattern B: Arena (Competing Prototypes for Ambiguous Problems)

Use when 2–3 plausible architectures or perf strategies exist and the best choice depends on real measurements rather than debate.

1. **Freeze one objective scoring harness** upfront (exact benchmark command, p50/p95/RSS metric, or pass/fail test suite).
2. **Spawn 2–3 bounded worktree attempts** exploring genuinely distinct designs (e.g., lock-free queue vs. batch coalescing).
3. **Compare side-by-side** on real measured output, diff size, and maintainability.
4. **Merge the winner** (optionally cherry-picking clean tests/ideas from runners-up) and delete losing worktrees cleanly.
