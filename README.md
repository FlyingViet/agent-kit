# agent-kit

A **harness-agnostic, zero-dependency engineering kit** for bringing deterministic gates, open `SKILL.md` playbooks, specialist review checklists, and unified PreToolUse guardrails into any repository—whether you and your team use **Claude Code**, **Codex CLI**, **GitHub Copilot CLI**, **Cursor**, or plain git + CI.

No custom desktop harness or daemon required. Everything runs with Python 3 stdlib + POSIX shell.

## Start Here (First 5 Minutes — New to AI Coding Agents?)

You don't need to know anything about hooks, prompts, or agent harnesses to get value immediately.

### Plain-English Glossary
- **`AGENTS.md`:** A short (`<150`-line) rulebook your AI coding tool reads automatically so it knows how to test, verify, and stay safe in your repo.
- **`skills/` (`SKILL.md`):** Step-by-step recipes your AI pulls in only when needed (fixing bugs, reviewing diffs, profiling slow code).
- **`agents/`:** Focused reviewer checklists (security, QA/release, performance, UI/UX).
- **`gates/` (`make verify`):** Fast automated scripts that catch leaked secrets, failing tests, and vague PR checklists before code leaves your machine.
- **`policy/policy.json`:** Hard safety guardrails (`allow` / `ask` / `deny`) blocking accidental `sudo`, `rm -rf` outside your repo, or unapproved force-pushes.

### Step 1: See It Work in 30 Seconds
```bash
make demo
```
This runs on an isolated temporary copy of `examples/sample-repo/` and shows the verifier passing, the secret scanner catching a fake token, the `DONE WHEN` checker catching a vague PR, and the safety hook blocking `sudo rm -rf /`.

### Step 2: Wire It Into Any Repo in One Command
```bash
./scripts/setup.sh --target /path/to/your-repo
```
Or run `./scripts/setup.sh` with no arguments for guided interactive setup (auto-detects Claude Code, Cursor, Copilot CLI, and Codex CLI, and optionally wires the Claude PreToolUse safety hook safely with a `.bak` backup).

### Step 3: Copy-Paste Starter Prompts
Once wired into your repo, open **Claude Code**, **Cursor**, **Copilot CLI**, or **Codex CLI** and type prompts like:
- **Fix a bug cleanly:** `"Use task-router to diagnose and fix <bug description>, add a regression test, and run make verify."`
- **Review your PR before pushing:** `"Run proof-based-review on my current branch diff. Only report blockers proven by running a test or repro command."`
- **Speed up slow code:** `"Use profile-first-perf to capture a baseline on <command>, identify the top bottleneck, and verify before/after metrics."`
- **Turn a rough week into permanent checks:** `"Run retro-to-gate using make retro and propose 1–2 fast checks for our highest-churn bug files."`
- **Split a big refactor safely:** `"Use parallel-swarm to design disjoint file slices and lock shared interfaces before parallel edits."`

---

## Architecture (Four Portable Layers)

| Layer | Files | Purpose | Works In |
| :--- | :--- | :--- | :--- |
| **1. Deterministic Gates** | `gates/verify.py`, `gates/secret_scan.py`, `gates/done_when_check.py`, `.githooks/pre-push` | Fast, repeatable pass/fail verification wired into pre-push hooks and CI | Every harness + human engineers |
| **2. Core Rules & Skills** | `AGENTS.md`, `skills/*/SKILL.md` | Single `<150`-line instruction file + open `SKILL.md` playbooks | Claude Code, Copilot CLI, Codex CLI, Cursor |
| **3. Specialists & Policy** | `agents/*.md`, `policy/policy.json`, `policy/pre_tool_hook.py` | Reviewer checklists + unified `deny > ask > allow` PreToolUse hook shim | Claude Code, Copilot CLI, Cursor, generic hooks |
| **4. Stateless Memory** | `templates/runbook.md`, `templates/pr-handoff.md` | Capped runbooks + machine-verifiable `DONE WHEN` templates | Git / PRs / async agents |

## Quickstart

### 1. Validate this kit locally

```bash
make verify
```

### 2. Wire into any target repository (non-destructive)

Dry-run first to inspect what will be linked:

```bash
./scripts/sync-adapters.sh --target /path/to/your-repo --dry-run
```

Apply symlinks (or use `--mode copy` for self-contained commits in a shared team repo):

```bash
./scripts/sync-adapters.sh --target /path/to/your-repo --mode symlink --with-hooks
```

What `sync-adapters.sh` configures in the target repo:
- Thin 1-line adapter stubs (`CLAUDE.md`, `.github/copilot-instructions.md`, `.cursor/rules/agents.mdc`) pointing to `AGENTS.md` (never overwrites existing files without `--force`).
- Symlinks (or copies) `skills/*` into `.claude/skills/`, `.github/skills/`, and `.codex/skills/`.
- Symlinks (or copies) `agents/*` into `.claude/agents/` and `.github/agents/`.
- Optionally installs `.githooks/pre-push` via `git config core.hooksPath` when `--with-hooks` is passed.

### 3. Wire the PreToolUse Guardrail Hook

`policy/pre_tool_hook.py` reads tool invocation JSON from `stdin`, evaluates `policy/policy.json` (`deny > ask > allow` with optional per-project overrides), and returns a structured decision compatible with Claude Code, Copilot CLI, and Cursor hooks.

Test it directly:

```bash
echo '{"tool_name":"Bash","tool_input":{"command":"rm -rf /tmp/build"}}' \
  | python3 policy/pre_tool_hook.py --cwd "$(pwd)" --format generic
```

See `templates/claude-settings.hooks.json` for a ready-to-paste PreToolUse hook config.

### 4. Customize Per-Repo Verification

Drop an optional `agent-kit.verify.json` in any adopting repository to run project-specific lint/typecheck/test commands alongside the built-in gates:

```json
{
  "max_agents_md_lines": 150,
  "commands": [
    {"name": "unit-tests", "cmd": ["pytest", "-q"]}
  ]
}
```

## Day-1 Rollout Playbook at a New Company

1. **Start privately on day 1:** Clone `agent-kit` alongside your work repos and use `--mode symlink` locally or load `policy/pre_tool_hook.py` in your own user hook config.
2. **Earn trust with deterministic gates:** Turn the team's first two recurring CI or review pain points into fast checks inside `scripts/verify` + short rules in `AGENTS.md`.
3. **Make it opt-in and team-owned:** Propose checking in `.agents/` + `AGENTS.md` + `make verify` so teammates on Claude Code, Cursor, Codex, or Copilot share the same quality bar with zero vendor lock-in.

## Layout

```text
agent-kit/
├── AGENTS.md                        # Distilled core guardrails (<150 lines)
├── Makefile                         # make verify | test | scan
├── policy/
│   ├── policy.json                  # Tool-agnostic allow / ask / deny rules
│   └── pre_tool_hook.py             # Universal PreToolUse hook shim
├── gates/
│   ├── verify.py                    # Single-entry deterministic gate runner
│   ├── secret_scan.py               # Secret, private-path & denylist diff scanner
│   ├── done_when_check.py           # Verifiable DONE WHEN PR/handoff validator
│   └── retro_mine.py                # Git fix-churn & prose-bloat miner (make retro)
├── skills/                          # 9 open SKILL.md playbooks (router, review, retro, swarm + 5 core)
├── agents/                          # Portable coding specialist checklists
├── templates/                       # Runbook, PR handoff & hook config templates
├── scripts/
│   ├── setup.sh                     # Guided one-command installer (+ Claude hook merger)
│   └── sync-adapters.sh             # Multi-harness adapter linker/installer
├── examples/
│   ├── run-demo.sh                  # 30-second isolated demo (make demo)
│   └── sample-repo/                 # Minimal project showing verify, secret scan & DONE WHEN
└── tests/
    └── test_agent_kit.py            # Automated test suite (stdlib unittest)
```
