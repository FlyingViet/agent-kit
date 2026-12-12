#!/usr/bin/env bash
# Wire agent-kit into any target repository for Claude Code, Copilot CLI,
# Codex CLI, Cursor, and optional git pre-push hooks.
#
# Usage:
#   ./scripts/sync-adapters.sh --target /path/to/repo [--mode symlink|copy] [--with-hooks] [--force] [--dry-run] [--check]

set -euo pipefail

KIT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TARGET=""
MODE="symlink"
WITH_HOOKS=0
FORCE=0
DRY_RUN=0
CHECK_ONLY=0

usage() {
  cat <<'EOF'
Usage: sync-adapters.sh --target <repo-dir> [options]

Options:
  --target <dir>   Target repository root (required)
  --mode <mode>    symlink (default) or copy
  --with-hooks     Install .githooks/pre-push and set git core.hooksPath
  --force          Overwrite existing non-managed adapter files
  --dry-run        Print actions without changing any files
  --check          Verify adapters exist and are valid (exits non-zero if drifted)
  -h, --help       Show this help
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --target) TARGET="${2:-}"; shift 2 ;;
    --mode) MODE="${2:-}"; shift 2 ;;
    --with-hooks) WITH_HOOKS=1; shift ;;
    --force) FORCE=1; shift ;;
    --dry-run) DRY_RUN=1; shift ;;
    --check) CHECK_ONLY=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Unknown argument: $1" >&2; usage >&2; exit 2 ;;
  esac
done

if [[ -z "$TARGET" ]]; then
  echo "Error: --target is required." >&2
  usage >&2
  exit 2
fi

if [[ "$MODE" != "symlink" && "$MODE" != "copy" ]]; then
  echo "Error: --mode must be 'symlink' or 'copy'." >&2
  exit 2
fi

TARGET="$(cd "$TARGET" && pwd)"
if [[ "$TARGET" == "$KIT_ROOT" ]]; then
  echo "Error: --target cannot be the agent-kit source repository itself." >&2
  exit 2
fi

DRIFT=0

log_act() {
  echo "[sync-adapters] $*"
}

ensure_dir() {
  local dir="$1"
  if [[ "$CHECK_ONLY" -eq 1 || "$DRY_RUN" -eq 1 ]]; then
    return 0
  fi
  mkdir -p "$dir"
}

install_entry() {
  local src="$1"
  local dst="$2"
  local label="$3"

  if [[ "$CHECK_ONLY" -eq 1 ]]; then
    if [[ ! -e "$dst" && ! -L "$dst" ]]; then
      echo "[MISS] $label ($dst)"
      DRIFT=1
    elif [[ -L "$dst" && ! -e "$dst" ]]; then
      echo "[BROKEN SYMLINK] $label ($dst)"
      DRIFT=1
    fi
    return 0
  fi

  if [[ -e "$dst" || -L "$dst" ]]; then
    if [[ -L "$dst" ]]; then
      local cur
      cur="$(readlink "$dst")"
      if [[ "$MODE" == "symlink" && "$cur" == "$src" ]]; then
        return 0
      fi
      if [[ "$DRY_RUN" -eq 1 ]]; then
        log_act "would replace symlink $dst -> $src"
        return 0
      fi
      rm -f "$dst"
    elif [[ "$FORCE" -eq 1 ]]; then
      if [[ "$DRY_RUN" -eq 1 ]]; then
        log_act "would overwrite $dst from $src"
        return 0
      fi
      rm -rf "$dst"
    else
      log_act "skip existing $dst (pass --force to overwrite)"
      return 0
    fi
  fi

  if [[ "$DRY_RUN" -eq 1 ]]; then
    log_act "would $MODE $dst <- $src"
    return 0
  fi

  ensure_dir "$(dirname "$dst")"
  if [[ "$MODE" == "symlink" ]]; then
    ln -s "$src" "$dst"
  else
    cp -R "$src" "$dst"
  fi
  log_act "$MODE $label -> ${dst#"$TARGET"/}"
}

write_stub() {
  local dst="$1"
  local content="$2"
  local marker="agent-kit:managed-stub"

  if [[ "$CHECK_ONLY" -eq 1 ]]; then
    if [[ ! -f "$dst" ]]; then
      echo "[MISS] stub ${dst#"$TARGET"/}"
      DRIFT=1
    fi
    return 0
  fi

  if [[ -f "$dst" ]]; then
    if grep -q "$marker" "$dst" 2>/dev/null || [[ "$FORCE" -eq 1 ]]; then
      :
    else
      log_act "skip existing ${dst#"$TARGET"/} (pass --force to overwrite)"
      return 0
    fi
  fi

  if [[ "$DRY_RUN" -eq 1 ]]; then
    log_act "would write stub ${dst#"$TARGET"/}"
    return 0
  fi

  ensure_dir "$(dirname "$dst")"
  printf '%s\n' "$content" > "$dst"
  log_act "wrote stub ${dst#"$TARGET"/}"
}

# 1. Canonical AGENTS.md (copy if absent so the target repo can customize it)
if [[ "$CHECK_ONLY" -eq 1 ]]; then
  if [[ ! -f "$TARGET/AGENTS.md" ]]; then
    echo "[MISS] AGENTS.md"
    DRIFT=1
  fi
elif [[ ! -f "$TARGET/AGENTS.md" || "$FORCE" -eq 1 ]]; then
  if [[ "$DRY_RUN" -eq 1 ]]; then
    log_act "would copy starter AGENTS.md -> $TARGET/AGENTS.md"
  else
    cp "$KIT_ROOT/AGENTS.md" "$TARGET/AGENTS.md"
    log_act "installed starter AGENTS.md"
  fi
else
  log_act "keep existing AGENTS.md"
fi

# 2. Thin harness instruction stubs pointing to AGENTS.md
STUB_CLAUDE=$'<!-- agent-kit:managed-stub -->\nFollow all repository instructions and engineering guardrails in `AGENTS.md`.'
STUB_COPILOT=$'<!-- agent-kit:managed-stub -->\nFollow all repository instructions and engineering guardrails in `AGENTS.md`.'
STUB_CURSOR=$'---\ndescription: Follow repository AGENTS.md engineering guardrails\nalwaysApply: true\n---\n<!-- agent-kit:managed-stub -->\nFollow all repository instructions and engineering guardrails in `AGENTS.md`.'

write_stub "$TARGET/CLAUDE.md" "$STUB_CLAUDE"
write_stub "$TARGET/.github/copilot-instructions.md" "$STUB_COPILOT"
write_stub "$TARGET/.cursor/rules/agents.mdc" "$STUB_CURSOR"

# 3. Skills across Claude Code, Copilot CLI, and Codex CLI
for skill_dir in "$KIT_ROOT/skills"/*; do
  [[ -d "$skill_dir" ]] || continue
  skill_name="$(basename "$skill_dir")"
  install_entry "$skill_dir" "$TARGET/.claude/skills/$skill_name" "claude skill:$skill_name"
  install_entry "$skill_dir" "$TARGET/.github/skills/$skill_name" "copilot skill:$skill_name"
  install_entry "$skill_dir" "$TARGET/.codex/skills/$skill_name" "codex skill:$skill_name"
done

# 4. Specialist agents across Claude Code and Copilot CLI
for agent_file in "$KIT_ROOT/agents"/*.md; do
  [[ -f "$agent_file" ]] || continue
  agent_name="$(basename "$agent_file")"
  install_entry "$agent_file" "$TARGET/.claude/agents/$agent_name" "claude agent:$agent_name"
  install_entry "$agent_file" "$TARGET/.github/agents/$agent_name" "copilot agent:$agent_name"
done

# 5. Optional git pre-push hook wiring
if [[ "$WITH_HOOKS" -eq 1 ]]; then
  if [[ "$CHECK_ONLY" -eq 1 ]]; then
    if [[ ! -x "$TARGET/.githooks/pre-push" ]]; then
      echo "[MISS] .githooks/pre-push"
      DRIFT=1
    fi
  elif [[ "$DRY_RUN" -eq 1 ]]; then
    log_act "would install .githooks/pre-push and set git core.hooksPath=.githooks"
  else
    ensure_dir "$TARGET/.githooks"
    cat > "$TARGET/.githooks/pre-push" <<EOF
#!/usr/bin/env bash
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1
ROOT="\$(git rev-parse --show-toplevel)"
exec python3 "$KIT_ROOT/gates/verify.py" --root "\$ROOT" --pre-push
EOF
    chmod +x "$TARGET/.githooks/pre-push"
    if [[ -d "$TARGET/.git" ]]; then
      git -C "$TARGET" config core.hooksPath .githooks
    fi
    log_act "installed .githooks/pre-push"
  fi
fi

if [[ "$CHECK_ONLY" -eq 1 ]]; then
  if [[ "$DRIFT" -ne 0 ]]; then
    echo "sync-adapters --check: DRIFT DETECTED" >&2
    exit 1
  fi
  echo "sync-adapters --check: OK"
fi
