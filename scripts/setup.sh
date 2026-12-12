#!/usr/bin/env bash
# One-command interactive or non-interactive setup for agent-kit.
#
# Usage:
#   ./scripts/setup.sh
#   ./scripts/setup.sh --target /path/to/repo --yes [--mode symlink|copy] [--wire-claude-hook] [--claude-settings PATH]

set -euo pipefail

KIT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TARGET=""
MODE="symlink"
WITH_HOOKS=1
WIRE_CLAUDE_HOOK=0
CLAUDE_SETTINGS="${HOME}/.claude/settings.json"
YES=0

usage() {
  cat <<'EOF'
Usage: setup.sh [options]

Options:
  --target <dir>            Target git repository to wire agent-kit into
  --mode <symlink|copy>     symlink (default) or copy
  --no-git-hooks            Skip installing .githooks/pre-push in target repo
  --wire-claude-hook        Safely merge PreToolUse guardrail hook into Claude settings JSON
  --claude-settings <path>  Override Claude settings path (default: ~/.claude/settings.json)
  --yes                     Non-interactive mode (accept defaults without prompting)
  -h, --help                Show this help
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --target) TARGET="${2:-}"; shift 2 ;;
    --mode) MODE="${2:-}"; shift 2 ;;
    --no-git-hooks) WITH_HOOKS=0; shift ;;
    --wire-claude-hook) WIRE_CLAUDE_HOOK=1; shift ;;
    --claude-settings) CLAUDE_SETTINGS="${2:-}"; shift 2 ;;
    --yes|-y) YES=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Unknown argument: $1" >&2; usage >&2; exit 2 ;;
  esac
done

detect_tools() {
  local found=()
  command -v claude >/dev/null 2>&1 && found+=("Claude Code")
  command -v cursor >/dev/null 2>&1 && found+=("Cursor")
  command -v codex >/dev/null 2>&1 && found+=("Codex CLI")
  command -v copilot >/dev/null 2>&1 && found+=("Copilot CLI")
  command -v gh >/dev/null 2>&1 && found+=("GitHub CLI")
  if [[ ${#found[@]} -eq 0 ]]; then
    echo "none detected in PATH (git + python3 still work everywhere)"
  else
    local IFS=", "
    echo "${found[*]}"
  fi
}

echo "=== agent-kit setup ==="
echo "Detected tools: $(detect_tools)"

if [[ -z "$TARGET" ]]; then
  if [[ "$YES" -eq 1 ]]; then
    echo "Error: --target is required in --yes mode." >&2
    exit 2
  fi
  read -r -p "Path to target repository (or leave blank to run the 30s demo): " TARGET
  if [[ -z "$TARGET" ]]; then
    exec "$KIT_ROOT/examples/run-demo.sh"
  fi
fi

# Expand leading ~ if entered interactively.
TARGET="${TARGET/#\~/$HOME}"
if [[ ! -d "$TARGET" ]]; then
  echo "Error: directory not found: $TARGET" >&2
  exit 1
fi

if [[ "$YES" -eq 0 ]]; then
  read -r -p "Install mode [symlink/copy] (default: $MODE): " ans_mode
  [[ -n "$ans_mode" ]] && MODE="$ans_mode"
  read -r -p "Install pre-push verification hook? [Y/n]: " ans_hooks
  [[ "${ans_hooks,,}" == "n" ]] && WITH_HOOKS=0
  read -r -p "Wire Claude Code PreToolUse safety hook into $CLAUDE_SETTINGS? [y/N]: " ans_claude
  [[ "${ans_claude,,}" == "y" ]] && WIRE_CLAUDE_HOOK=1
fi

SYNC_ARGS=(--target "$TARGET" --mode "$MODE")
[[ "$WITH_HOOKS" -eq 1 ]] && SYNC_ARGS+=(--with-hooks)
"$KIT_ROOT/scripts/sync-adapters.sh" "${SYNC_ARGS[@]}"

if [[ "$WIRE_CLAUDE_HOOK" -eq 1 ]]; then
  PYTHONDONTWRITEBYTECODE=1 python3 - "$CLAUDE_SETTINGS" "$KIT_ROOT" <<'PY'
import json, shutil, sys
from pathlib import Path

settings_path = Path(sys.argv[1]).expanduser()
kit_root = Path(sys.argv[2]).resolve()
hook_cmd = f"PYTHONDONTWRITEBYTECODE=1 python3 {kit_root}/policy/pre_tool_hook.py --format claude"

settings_path.parent.mkdir(parents=True, exist_ok=True)
data = {}
if settings_path.is_file():
    raw = settings_path.read_text(encoding="utf-8").strip()
    if raw:
        data = json.loads(raw)
    backup = settings_path.with_suffix(settings_path.suffix + ".bak")
    shutil.copy2(settings_path, backup)
    print(f"[setup] Backed up existing settings to {backup}")

hooks = data.setdefault("hooks", {})
pre_list = hooks.setdefault("PreToolUse", [])
already = any(
    isinstance(entry, dict)
    and any(
        isinstance(h, dict) and str(h.get("command", "")).endswith("policy/pre_tool_hook.py --format claude")
        for h in (entry.get("hooks") or [])
    )
    for entry in pre_list
)
if already:
    print(f"[setup] Claude PreToolUse hook already configured in {settings_path}")
else:
    pre_list.append(
        {
            "matcher": "Bash|Write|Edit|MultiEdit|mcp__.*",
            "hooks": [{"type": "command", "command": hook_cmd}],
        }
    )
    settings_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print(f"[setup] Wired PreToolUse hook into {settings_path}")
PY
fi

echo ""
echo "Setup complete! Next steps in $TARGET:"
echo "  1. Open your AI coding tool (Claude Code, Cursor, Copilot CLI, or Codex CLI)."
echo "  2. Try prompting: \"Use task-router to inspect this repo and plan my next fix.\""
echo "  3. Before pushing, run: python3 $KIT_ROOT/gates/verify.py --root \"$TARGET\""
