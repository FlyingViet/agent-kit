---
name: task-router
description: Single entry-point engineering router that classifies an incoming goal into a concrete tactical playbook, defines machine-verifiable DONE WHEN criteria upfront, and chains the right specialist skills automatically.
---

# Task Router

Use this as the default starting playbook for non-trivial engineering tasks. State the checkable exit condition before editing code, route to the matching tactical flow below, and never declare done without observed proof.

## Step 1: Classify & Define `DONE WHEN`

Pick the primary playbook (combine at most two) and write 2–4 machine-verifiable exit checks before touching files:

| Task Type | Tactical Playbook | Skills / Roles to Chain |
| :--- | :--- | :--- |
| **Bug fix** | 1) Reproduce with the smallest command/test. 2) Pin root cause with a failing test. 3) Apply minimal fix. 4) If this is hit #2 of the same class, run `batch-sweeps` + `deterministic-gates`. | `batch-sweeps`, `deterministic-gates` |
| **Feature build** | 1) Lock data contract/types/interfaces first. 2) Implement the smallest complete vertical slice. 3) Add focused behavior tests. 4) Run `proof-based-review`. | `proof-based-review`, `stateless-handoffs` |
| **Perf optimization** | 1) Capture steady-state baseline (p50/p95/RSS). 2) Rank top 1–2 hotspots. 3) Test one hypothesis at a time. 4) Keep only measured wins; revert regressions. | `profile-first-perf`, `perf-architect` |
| **PR / diff hardening** | 1) Run `make verify`. 2) Run adversarial `proof-based-review` (execution-proven findings only). 3) Validate PR `DONE WHEN` with `gates/done_when_check.py`. | `proof-based-review`, `security-auditor` |
| **Incident / trace forensics** | 1) Preserve logs/artifacts before mutating state. 2) Build a grounded timeline. 3) Isolate minimal repro. 4) Encode permanent guard via `deterministic-gates`. | `deterministic-gates`, `retro-to-gate` |
| **UI / visual parity** | 1) Inspect real rendered output across target viewports. 2) Check overflow, contrast, states, and accessibility. 3) Re-verify rendered output after edits. | `ui-ux-reviewer` |
| **Release / deploy** | 1) Verify `make verify` on exact release commit. 2) Launch and smoke-test optimized release artifact. 3) Record real SHA, build ID, and live check output. | `safe-release-qa`, `qa-release-gatekeeper` |
| **Multi-module refactor** | 1) Lock shared interfaces on base branch. 2) Slice disjoint file scopes across parallel workers (`parallel-swarm`). 3) Re-run full verification post-merge. | `parallel-swarm`, `stateless-handoffs` |

## Step 2: Enforce Stop-and-Pivot Triggers

- **2 same-class stops** -> immediately pivot to `batch-sweeps`.
- **Irreversible action** (prod mutation, external message, billing, force push, external delete) -> pause for explicit approval.
- **Repeated friction after ship** -> run `retro-to-gate` to encode a deterministic check and prune prose.
