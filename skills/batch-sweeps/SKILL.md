---
name: batch-sweeps
description: Stop serial one-bug-at-a-time trial-and-error loops after hitting two stops of the same failure class, run an offline corpus audit across the entire codebase or artifact set, and resolve the full class in one pass.
---

# Batch Offline Sweeps

Discovering one missing symbol, schema mismatch, broken import, or flaky call site per multi-minute build/test run scales linearly and wastes wall time.

## When to Trigger

Immediately pause live discovery loops after **2 stops of the same root class** (e.g., missing enum/switch handlers, repeated type errors across modules, repeated serialization mismatches, unmigrated call sites).

## Procedure

1. **Classify the root pattern** behind the two failures (structural signature, AST/regex/binary pattern, or contract invariant).
2. **Build an offline census script** that scans the entire repository, schema set, or artifact corpus in seconds and reports the exact total count of remaining instances.
3. **Validate on 1 small sample** to confirm zero false positives and clean transformation.
4. **Execute the batch fix** across all remaining instances in one pass.
5. **Verify the full count drops to zero** and add a regression check so new instances cannot creep back in.
