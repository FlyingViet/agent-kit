#!/usr/bin/env python3
"""Single-entry deterministic verification runner for agent-kit and adopting repos."""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

KIT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_MAX_AGENTS_LINES = 150


def _run_step(name: str, fn) -> dict[str, Any]:
    t0 = time.monotonic()
    ok, detail = fn()
    return {
        "name": name,
        "ok": ok,
        "elapsed_ms": round((time.monotonic() - t0) * 1000, 1),
        "detail": detail,
    }


def check_agents_md(root: Path, max_lines: int) -> tuple[bool, str]:
    agents_md = root / "AGENTS.md"
    if not agents_md.is_file():
        return True, "No AGENTS.md present (skipped)"
    lines = agents_md.read_text(encoding="utf-8").splitlines()
    if len(lines) > max_lines:
        return False, f"AGENTS.md has {len(lines)} lines (cap: {max_lines})"
    return True, f"AGENTS.md is {len(lines)}/{max_lines} lines"


def check_skills_frontmatter(root: Path) -> tuple[bool, str]:
    skills_dir = root / "skills"
    if not skills_dir.is_dir():
        return True, "No skills/ directory (skipped)"

    skill_files = sorted(skills_dir.glob("*/SKILL.md"))
    if not skill_files:
        return False, "skills/ exists but contains no */SKILL.md files"

    errors: list[str] = []
    for path in skill_files:
        text = path.read_text(encoding="utf-8")
        if not text.startswith("---\n"):
            errors.append(f"{path.relative_to(root)}: missing YAML frontmatter")
            continue
        end = text.find("\n---", 4)
        if end == -1:
            errors.append(f"{path.relative_to(root)}: unterminated YAML frontmatter")
            continue
        fm = text[4:end]
        name_m = re.search(r"(?m)^name:\s*(.+)$", fm)
        desc_m = re.search(r"(?m)^description:\s*(.+)$", fm)
        if not name_m or not name_m.group(1).strip():
            errors.append(f"{path.relative_to(root)}: missing frontmatter 'name'")
        elif name_m.group(1).strip().strip("\"'") != path.parent.name:
            errors.append(
                f"{path.relative_to(root)}: frontmatter name != folder '{path.parent.name}'"
            )
        if not desc_m or not desc_m.group(1).strip():
            errors.append(f"{path.relative_to(root)}: missing frontmatter 'description'")

    if errors:
        return False, "; ".join(errors)
    return True, f"Validated {len(skill_files)} SKILL.md file(s)"


def check_policy_schema(root: Path) -> tuple[bool, str]:
    policy_path = root / "policy" / "policy.json"
    if not policy_path.is_file():
        return True, "No policy/policy.json (skipped)"
    try:
        data = json.loads(policy_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return False, f"Invalid JSON: {exc}"

    if not isinstance(data.get("rules"), list):
        return False, "policy.json missing 'rules' list"

    seen_ids: set[str] = set()
    for idx, rule in enumerate(data["rules"]):
        rid = rule.get("id")
        dec = rule.get("decision")
        if not rid or rid in seen_ids:
            return False, f"Rule #{idx} missing or duplicate id '{rid}'"
        seen_ids.add(rid)
        if dec not in {"allow", "ask", "deny"}:
            return False, f"Rule '{rid}' has invalid decision '{dec}'"
        for key in ("commandPatterns", "pathPatterns", "toolNamePatterns"):
            for pat in rule.get(key) or []:
                try:
                    re.compile(pat)
                except re.error as exc:
                    return False, f"Rule '{rid}' invalid regex in {key}: {exc}"
    return True, f"Validated {len(data['rules'])} policy rule(s)"


def check_secret_scan(root: Path) -> tuple[bool, str]:
    scanner = root / "gates" / "secret_scan.py"
    if not scanner.is_file():
        scanner = KIT_ROOT / "gates" / "secret_scan.py"
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    proc = subprocess.run(
        [sys.executable, str(scanner), "--root", str(root), "--all-tracked", "--json"],
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    if proc.returncode == 0:
        return True, "0 secret/privacy findings"
    try:
        payload = json.loads(proc.stdout)
        count = payload.get("count", "?")
        first = (payload.get("findings") or [{}])[0]
        return False, f"{count} finding(s), e.g. {first.get('source')}:{first.get('line')} [{first.get('rule')}]"
    except json.JSONDecodeError:
        return False, (proc.stdout + proc.stderr).strip()[:200]


def check_shell_syntax(root: Path) -> tuple[bool, str]:
    candidates: list[Path] = []
    if (root / "scripts").is_dir():
        candidates.extend(sorted((root / "scripts").glob("*.sh")))
    if (root / "examples").is_dir():
        candidates.extend(sorted((root / "examples").glob("*.sh")))
    candidates.append(root / ".githooks" / "pre-push")
    scripts = [p for p in candidates if p.is_file()]
    if not scripts:
        return True, "No shell scripts to check"
    proc = subprocess.run(
        ["bash", "-n", *[str(s) for s in scripts]],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        return False, proc.stderr.strip()[:200]
    return True, f"bash -n passed for {len(scripts)} script(s)"


def check_custom_command(root: Path, cmd: list[str]) -> tuple[bool, str]:
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    proc = subprocess.run(cmd, cwd=root, capture_output=True, text=True, env=env, check=False)
    output = (proc.stdout + "\n" + proc.stderr).strip()
    tail = output.splitlines()[-1] if output else f"exit {proc.returncode}"
    return proc.returncode == 0, tail[:180]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run deterministic verification gates")
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--pre-push", action="store_true")
    parser.add_argument("--json", dest="as_json", action="store_true")
    args = parser.parse_args(argv)

    root = args.root.resolve()
    cfg_path = root / "agent-kit.verify.json"
    cfg: dict[str, Any] = {}
    if cfg_path.is_file():
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))

    max_lines = int(cfg.get("max_agents_md_lines", DEFAULT_MAX_AGENTS_LINES))

    results = [
        _run_step("secret-scan", lambda: check_secret_scan(root)),
        _run_step("agents-md-budget", lambda: check_agents_md(root, max_lines)),
        _run_step("skills-schema", lambda: check_skills_frontmatter(root)),
        _run_step("policy-schema", lambda: check_policy_schema(root)),
        _run_step("shell-syntax", lambda: check_shell_syntax(root)),
    ]

    if (root / "tests").is_dir() and not cfg.get("commands"):
        results.append(
            _run_step(
                "unit-tests",
                lambda: check_custom_command(
                    root, [sys.executable, "-m", "unittest", "discover", "-s", "tests"]
                ),
            )
        )

    for entry in cfg.get("commands") or []:
        name = str(entry.get("name", "custom"))
        cmd = [str(part) for part in (entry.get("cmd") or [])]
        if cmd:
            results.append(_run_step(name, lambda c=cmd: check_custom_command(root, c)))

    overall_ok = all(r["ok"] for r in results)
    if args.as_json:
        print(json.dumps({"ok": overall_ok, "steps": results}, indent=2))
    else:
        for r in results:
            tag = "PASS" if r["ok"] else "FAIL"
            print(f"[{tag}] {r['name']} ({r['elapsed_ms']} ms) — {r['detail']}")
        print(f"\nverify: {'PASS' if overall_ok else 'FAIL'} ({sum(r['ok'] for r in results)}/{len(results)} gates)")

    return 0 if overall_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
