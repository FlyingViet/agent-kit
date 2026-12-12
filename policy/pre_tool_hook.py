#!/usr/bin/env python3
"""Harness-agnostic PreToolUse policy gate.

Evaluates a single policy.json (precedence: deny > ask > allow) against tool call
JSON from stdin. Compatible with Claude Code, Copilot CLI, Cursor, and generic
hook runners. Zero external dependencies (Python 3 stdlib only).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import sys
from pathlib import Path
from typing import Any

PRECEDENCE = {"deny": 3, "ask": 2, "allow": 1}
DEFAULT_POLICY_PATH = Path(__file__).resolve().parent / "policy.json"
SHELL_TOOL_NAMES = {"bash", "shell", "run_command", "terminal", "exec"}


def load_policy(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, dict) or not isinstance(data.get("rules"), list):
        raise ValueError(f"Invalid policy schema in {path}")
    return data


def _extract_payload(event: dict[str, Any]) -> tuple[str, dict[str, Any], str]:
    tool_name = str(
        event.get("tool_name")
        or event.get("toolName")
        or event.get("tool")
        or event.get("name")
        or ""
    )
    raw_input = (
        event.get("tool_input")
        or event.get("toolArgs")
        or event.get("arguments")
        or event.get("input")
        or {}
    )
    if isinstance(raw_input, str):
        try:
            parsed = json.loads(raw_input)
            tool_input = parsed if isinstance(parsed, dict) else {"command": raw_input}
        except json.JSONDecodeError:
            tool_input = {"command": raw_input}
    elif isinstance(raw_input, dict):
        tool_input = raw_input
    else:
        tool_input = {}

    cwd = str(event.get("cwd") or event.get("workspace") or os.getcwd())
    return tool_name, tool_input, cwd


def _extract_command(tool_input: dict[str, Any]) -> str:
    for key in ("command", "cmd", "script"):
        val = tool_input.get(key)
        if isinstance(val, str) and val.strip():
            return val
    return ""


def _extract_paths(tool_input: dict[str, Any]) -> list[str]:
    found: list[str] = []
    for key in ("path", "file_path", "filePath", "target", "paths"):
        val = tool_input.get(key)
        if isinstance(val, str) and val:
            found.append(val)
        elif isinstance(val, list):
            found.extend(str(item) for item in val if isinstance(item, str) and item)
    return found


def _is_strictly_within(target: Path, roots: list[Path]) -> bool:
    for root in roots:
        if target == root:
            continue
        try:
            target.relative_to(root)
            return True
        except ValueError:
            continue
    return False


def _check_workspace_boundary(
    tool_name: str, command: str, cwd: str, boundary_cfg: dict[str, Any]
) -> dict[str, Any] | None:
    if not boundary_cfg.get("enabled", False):
        return None
    if tool_name.lower() not in SHELL_TOOL_NAMES or not command:
        return None

    try:
        tokens = shlex.split(command)
    except ValueError:
        tokens = command.split()

    if not tokens:
        return None

    workspace = Path(cwd).expanduser().resolve()
    allowed_roots = [workspace]
    for tmp in boundary_cfg.get("allowTempRoots", ["/tmp", "/private/tmp"]):
        allowed_roots.append(Path(tmp).resolve())

    # Scan each subcommand segment split by shell operators.
    segments: list[list[str]] = [[]]
    for tok in tokens:
        if tok in ("&&", "||", ";", "|"):
            segments.append([])
        else:
            segments[-1].append(tok)

    for seg in segments:
        if not seg or seg[0] not in ("rm", "/bin/rm"):
            continue
        recursive = False
        targets: list[str] = []
        end_opts = False
        for arg in seg[1:]:
            if not end_opts and arg == "--":
                end_opts = True
                continue
            if not end_opts and arg.startswith("-"):
                if "r" in arg.lower():
                    recursive = True
                continue
            targets.append(arg)
        if not recursive:
            continue
        for raw_target in targets:
            expanded = os.path.expandvars(os.path.expanduser(raw_target))
            p = Path(expanded)
            resolved = p.resolve() if p.is_absolute() else (workspace / p).resolve()
            if not _is_strictly_within(resolved, allowed_roots):
                return {
                    "decision": boundary_cfg.get("decisionOnEscapeDelete", "deny"),
                    "ruleId": "workspace-boundary-delete",
                    "reason": (
                        f"Recursive delete target '{raw_target}' resolves outside "
                        f"workspace '{workspace}'."
                    ),
                }
    return None


def _tool_matches(rule: dict[str, Any], tool_name: str) -> bool:
    tools = rule.get("tools")
    if not tools or "*" in tools:
        return True
    lowered = {str(t).lower() for t in tools}
    return tool_name.lower() in lowered


def _rule_matches(
    rule: dict[str, Any], tool_name: str, command: str, paths: list[str]
) -> bool:
    if not _tool_matches(rule, tool_name):
        return False

    has_selector = False
    tool_patterns = rule.get("toolNamePatterns") or []
    cmd_patterns = rule.get("commandPatterns") or []
    path_patterns = rule.get("pathPatterns") or []

    if tool_patterns:
        has_selector = True
        if any(re.search(pat, tool_name) for pat in tool_patterns):
            return True

    if cmd_patterns:
        has_selector = True
        if command and any(re.search(pat, command) for pat in cmd_patterns):
            return True

    if path_patterns:
        has_selector = True
        haystacks = list(paths)
        if command:
            haystacks.append(command)
        for hay in haystacks:
            if any(re.search(pat, hay) for pat in path_patterns):
                return True

    return not has_selector


def _active_rules(policy: dict[str, Any], cwd: str) -> list[dict[str, Any]]:
    rules = list(policy.get("rules") or [])
    resolved_cwd = str(Path(cwd).expanduser().resolve())
    for project in policy.get("projects") or []:
        prefix = str(project.get("pathPrefix") or "")
        if not prefix:
            continue
        resolved_prefix = str(Path(prefix).expanduser().resolve())
        if resolved_cwd == resolved_prefix or resolved_cwd.startswith(resolved_prefix + os.sep):
            rules.extend(project.get("rules") or [])
    return rules


def evaluate(event: dict[str, Any], policy: dict[str, Any]) -> dict[str, Any]:
    tool_name, tool_input, cwd = _extract_payload(event)
    command = _extract_command(tool_input)
    paths = _extract_paths(tool_input)

    matches: list[dict[str, Any]] = []
    boundary_hit = _check_workspace_boundary(
        tool_name, command, cwd, policy.get("workspaceBoundary") or {}
    )
    if boundary_hit:
        matches.append(boundary_hit)

    for rule in _active_rules(policy, cwd):
        if rule.get("enabled", True) is False:
            continue
        if _rule_matches(rule, tool_name, command, paths):
            decision = str(rule.get("decision", "ask")).lower()
            if decision not in PRECEDENCE:
                decision = "ask"
            matches.append(
                {
                    "decision": decision,
                    "ruleId": str(rule.get("id", "unnamed-rule")),
                    "reason": str(rule.get("reason", "Matched policy rule.")),
                }
            )

    if not matches:
        default_decision = str(policy.get("defaultDecision", "allow")).lower()
        return {
            "decision": default_decision if default_decision in PRECEDENCE else "allow",
            "ruleId": "default",
            "reason": "No restrictive policy rule matched.",
        }

    # Strict precedence: deny > ask > allow
    matches.sort(key=lambda item: PRECEDENCE[item["decision"]], reverse=True)
    return matches[0]


def format_output(result: dict[str, Any], fmt: str) -> dict[str, Any]:
    decision = result["decision"]
    reason = f"[{result['ruleId']}] {result['reason']}"

    if fmt == "claude":
        return {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": decision,
                "permissionDecisionReason": reason,
            }
        }
    if fmt == "copilot":
        return {
            "permissionDecision": decision,
            "permissionDecisionReason": reason,
            "ruleId": result["ruleId"],
        }
    return {
        "decision": decision,
        "ruleId": result["ruleId"],
        "reason": result["reason"],
    }


def _detect_format(event: dict[str, Any], requested: str) -> str:
    if requested != "auto":
        return requested
    if "hook_event_name" in event or "tool_name" in event:
        return "claude"
    if "toolName" in event:
        return "copilot"
    return "generic"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Evaluate tool call against policy.json")
    parser.add_argument("--policy", type=Path, default=DEFAULT_POLICY_PATH)
    parser.add_argument("--cwd", type=str, default=None)
    parser.add_argument(
        "--format",
        choices=["auto", "generic", "claude", "copilot"],
        default="auto",
    )
    args = parser.parse_args(argv)

    raw = sys.stdin.read().strip()
    event = json.loads(raw) if raw else {}
    if not isinstance(event, dict):
        event = {}
    if args.cwd:
        event["cwd"] = args.cwd

    policy = load_policy(args.policy)
    result = evaluate(event, policy)
    fmt = _detect_format(event, args.format)
    print(json.dumps(format_output(result, fmt)))
    # Exit 2 on deny only in generic CLI mode; hook runners read JSON decision on exit 0.
    if fmt == "generic" and result["decision"] == "deny":
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
