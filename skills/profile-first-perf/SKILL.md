---
name: profile-first-perf
description: Enforce measurement-driven performance engineering: profile bottlenecks before editing code, separate steady-state metrics from startup/cold-cache outliers, and validate every optimization with before/after numbers.
---

# Profile-First Performance Optimization

Unprofiled optimizations frequently bloat code, complicate maintenance, or regress tail latency.

## Procedure

1. **Capture a clean baseline** before changing a single line:
   - Record steady-state **p50, p95, throughput/FPS, and peak RSS/memory** from real tool output.
   - Separate steady-state work from startup, warm-up, or idle outliers so averages are never skewed.
2. **Rank bottlenecks by wall-time share:**
   - Focus only on the top 1–2 hotspots accounting for the largest share of execution time.
   - Verify whether the bottleneck is CPU-bound, GPU-bound, lock/sync-bound, or I/O-bound before designing a fix.
3. **Shrink the inner benchmark loop** (if full runs take >5 minutes) to a fast, representative ~2–3 minute inner check while reserving the full milestone benchmark for sign-off.
4. **Land one coherent hypothesis per measurement**, compare against baseline, and revert immediately if p50/p95 or memory regresses without a clear win.
5. **Report real before/after figures** directly from profiler/benchmark output—never extrapolate or estimate numbers.
