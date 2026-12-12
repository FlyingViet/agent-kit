# agent-kit

A **harness-agnostic, zero-dependency engineering kit** for bringing deterministic gates, open `SKILL.md` playbooks, specialist review checklists, and unified PreToolUse guardrails into any repository—whether you and your team use **Claude Code**, **Codex CLI**, **GitHub Copilot CLI**, **Cursor**, or plain git + CI.

No custom desktop harness or daemon required. Everything runs with Python 3 stdlib + POSIX shell.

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
│   └── sync-adapters.sh             # Multi-harness adapter linker/installer
└── tests/
    └── test_agent_kit.py            # Automated test suite (stdlib unittest)
```
