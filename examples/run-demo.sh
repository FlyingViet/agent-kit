#!/usr/bin/env bash
# 30-second interactive demo of agent-kit gates, secret scanner, DONE WHEN check,
# and PreToolUse policy hook. Runs strictly inside a temporary directory.

set -euo pipefail

export PYTHONDONTWRITEBYTECODE=1
KIT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

SAMPLE="$TMP_DIR/sample-repo"
cp -R "$KIT_ROOT/examples/sample-repo" "$SAMPLE"
git -C "$SAMPLE" init -q
git -C "$SAMPLE" add -A

echo "=== 1/4: Verify clean sample repo (tests + secret scan) ==="
python3 "$KIT_ROOT/gates/verify.py" --root "$SAMPLE"

echo ""
echo "=== 2/4: Catch an accidental secret leak before push ==="
python3 - "$SAMPLE" <<'PY'
from pathlib import Path
import sys
# Synthesize a fake token at runtime so the example repo stays clean.
fake_token = "ghp_" + "DemoExampleToken0000000000000000000000"
(Path(sys.argv[1]) / "leaked.py").write_text(f"TOKEN = '{fake_token}'\n", encoding="utf-8")
PY
if python3 "$KIT_ROOT/gates/secret_scan.py" --root "$SAMPLE" leaked.py; then
  echo "ERROR: expected secret_scan to catch leaked.py" >&2
  exit 1
else
  echo "(Caught cleanly — push would be blocked before leaving your machine.)"
fi
rm -f "$SAMPLE/leaked.py"

echo ""
echo "=== 3/4: Catch vague PR handoffs vs. verifiable DONE WHEN ==="
python3 "$KIT_ROOT/gates/done_when_check.py" "$SAMPLE/pr-good.md"
if python3 "$KIT_ROOT/gates/done_when_check.py" "$SAMPLE/pr-bad.md"; then
  echo "ERROR: expected done_when_check to reject pr-bad.md" >&2
  exit 1
else
  echo "(Caught cleanly — vague 'looks good' PRs fail fast.)"
fi

echo ""
echo "=== 4/4: PreToolUse policy guardrail decisions ==="
for cmd in "git status" "git push --force origin main" "sudo rm -rf /"; do
  out="$(printf '{"tool_name":"Bash","tool_input":{"command":"%s"}}' "$cmd" \
    | python3 "$KIT_ROOT/policy/pre_tool_hook.py" --cwd "$SAMPLE" --format generic || true)"
  echo "  command: $cmd"
  echo "    -> $out"
done

echo ""
echo "Demo complete! Wire agent-kit into your own repo with:"
echo "  $KIT_ROOT/scripts/setup.sh --target /path/to/your-repo"
