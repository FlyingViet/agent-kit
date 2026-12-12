# Engineering Agent Instructions

Single source of truth for all coding agents and harnesses (Claude Code, Codex CLI, Copilot CLI, Cursor, CI). Keep this file under 150 lines; move deep procedures into `docs/runbooks/` or `skills/`.

## Verification Entry Point

Run before every push, PR, or handoff claim:

```bash
make verify
```

Do not report a fix or release as complete without observed command output from the relevant verification gate.

## Core Engineering Guardrails

1. **Deterministic Gates Over Prose**
   - Prose prevents mistakes sometimes; automated checks prevent them every time.
   - Any failure class that occurs twice (crash on launch, secret leak, broken parser, flaky test, bad migration) must become a fast, deterministic check in `gates/` or CI.

2. **Batch Sweeps After Two Same-Class Stops**
   - Never debug one missing symbol, schema mismatch, or lint error per multi-minute run.
   - After hitting two stops of the same class, pause live loops, run an offline corpus audit across the full repo/artifact set, and fix the entire class in one pass.

3. **Profile Before Optimizing**
   - Never optimize blind. Measure p50/p95 latency, memory, and bottlenecks first, and separate steady-state metrics from startup/cold-cache outliers.
   - Ground every before/after claim in real command output—never estimate or invent numbers.

4. **Reversible = Autonomous; Irreversible = Ask**
   - Move fast and autonomously on reversible local work: reading code, refactoring, running builds/tests, local benchmarks, and read-only audits.
   - Always pause for explicit human approval before irreversible actions: production data mutations, spending/billing changes, outbound messages to people, destructive deletes outside the workspace, or public pushes with scanner findings.

5. **Safe Parallelism & Single Resource Ownership**
   - Keep mutable shared resources (shared staging DBs, GPUs, physical test devices, release locks) single-owner.
   - Run parallel subagents or worktrees only for orthogonal subsystems with disjoint file scopes.

6. **Stateless Handoffs & Machine-Verifiable `DONE WHEN`**
   - Write task briefs, PR descriptions, and runbooks so an agent with zero prior chat history can execute them: exact file paths, constraints, and verifiable exit criteria.
   - Never claim completion from prose alone—include commit SHA, test counts, or live check output.

7. **Concise, High-Signal Communication**
   - Lead with the actionable answer and one clear recommendation before background context.
   - Report unavailable, stale, or untested paths explicitly rather than silently skipping them.

## Skills & Specialist Roles

- Start non-trivial tasks with `skills/task-router/SKILL.md` to match a tactical playbook and define checkable exit criteria upfront.
- Tactical & principle playbooks (`skills/*/SKILL.md`): `task-router`, `proof-based-review`, `retro-to-gate` (`make retro`), `parallel-swarm`, `deterministic-gates`, `batch-sweeps`, `profile-first-perf`, `stateless-handoffs`, `safe-release-qa`.
- Reviewer checklists live in `agents/*.md` (`security-auditor`, `qa-release-gatekeeper`, `perf-architect`, `ui-ux-reviewer`).
- Tool-agnostic guardrails live in `policy/policy.json`, enforced by `policy/pre_tool_hook.py`.
