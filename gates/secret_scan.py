#!/usr/bin/env python3
"""Deterministic secret, personal-path, and denylist scanner.

Zero external dependencies. Scans tracked files, staged diffs, or commit ranges
before pushes or PRs.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

IGNORE_MARKER = "secret-scan:ignore"

# High-confidence patterns only to keep false positives near zero.
PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("private-key-header", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA |PGP )?PRIVATE KEY-----")),
    ("aws-access-key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("github-pat", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{36,}\b")),
    ("github-fine-grained-pat", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{22,}\b")),
    ("slack-token", re.compile(r"\bxox[baprs]-[0-9A-Za-z-]{10,}\b")),
    ("api-key-sk", re.compile(r"\bsk-(?:live|proj|ant)-[A-Za-z0-9_-]{20,}\b")),
    (
        "hardcoded-user-home-path",
        re.compile(r"(?<![A-Za-z0-9_])(?:/Users|/home)/(?!<|your|user|example|runner|ubuntu|ci|dev\b)[A-Za-z][A-Za-z0-9._-]{1,30}/"),
    ),
]

BINARY_EXTENSIONS = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".pdf",
    ".zip", ".tar", ".gz", ".bz2", ".xz", ".woff", ".woff2",
    ".dylib", ".so", ".o", ".a", ".exe", ".bin",
}


def load_denylist(root: Path, custom_path: Path | None = None) -> list[str]:
    candidates = [custom_path] if custom_path else [root / ".secret-denylist.txt"]
    terms: list[str] = []
    for path in candidates:
        if path and path.is_file():
            for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
                stripped = line.strip()
                if stripped and not stripped.startswith("#"):
                    terms.append(stripped)
    return terms


def scan_text(
    text: str, source: str, denylist: list[str] | None = None
) -> list[dict[str, object]]:
    findings: list[dict[str, object]] = []
    denylist = denylist or []
    for lineno, line in enumerate(text.splitlines(), start=1):
        if IGNORE_MARKER in line:
            continue
        for rule_id, regex in PATTERNS:
            if regex.search(line):
                findings.append(
                    {
                        "source": source,
                        "line": lineno,
                        "rule": rule_id,
                        "snippet": line.strip()[:120],
                    }
                )
        lowered = line.lower()
        for term in denylist:
            if term.lower() in lowered:
                findings.append(
                    {
                        "source": source,
                        "line": lineno,
                        "rule": "denylist-term",
                        "snippet": f"Matched denylist term ({len(term)} chars)",
                    }
                )
    return findings


def _git_lines(root: Path, args: list[str]) -> list[str]:
    proc = subprocess.run(
        ["git", *args],
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        return []
    return [line for line in proc.stdout.splitlines() if line]


def scan_files(root: Path, rel_paths: list[str], denylist: list[str]) -> list[dict[str, object]]:
    findings: list[dict[str, object]] = []
    for rel in rel_paths:
        path = root / rel
        if not path.is_file() or path.suffix.lower() in BINARY_EXTENSIONS:
            continue
        try:
            raw = path.read_bytes()
        except OSError:
            continue
        if b"\x00" in raw[:4096]:
            continue
        text = raw.decode("utf-8", errors="ignore")
        findings.extend(scan_text(text, rel, denylist))
    return findings


def scan_diff(root: Path, git_diff_args: list[str], denylist: list[str]) -> list[dict[str, object]]:
    proc = subprocess.run(
        ["git", "diff", "--unified=0", *git_diff_args],
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        return []
    findings: list[dict[str, object]] = []
    current_file = "<diff>"
    for line in proc.stdout.splitlines():
        if line.startswith("+++ b/"):
            current_file = line[6:]
            continue
        if line.startswith("+") and not line.startswith("+++"):
            added = line[1:]
            findings.extend(scan_text(added, current_file, denylist))
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Deterministic secret & privacy scanner")
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--all-tracked", action="store_true")
    parser.add_argument("--staged", action="store_true")
    parser.add_argument("--range", dest="commit_range", type=str, default=None)
    parser.add_argument("--denylist", type=Path, default=None)
    parser.add_argument("--json", dest="as_json", action="store_true")
    parser.add_argument("paths", nargs="*")
    args = parser.parse_args(argv)

    root = args.root.resolve()
    denylist = load_denylist(root, args.denylist)

    if args.paths:
        findings = scan_files(root, args.paths, denylist)
    elif args.staged:
        findings = scan_diff(root, ["--cached"], denylist)
    elif args.commit_range:
        findings = scan_diff(root, [args.commit_range], denylist)
    else:
        tracked = _git_lines(root, ["ls-files"])
        if tracked:
            findings = scan_files(root, tracked, denylist)
        else:
            rel_paths = [
                str(p.relative_to(root))
                for p in root.rglob("*")
                if p.is_file() and ".git" not in p.parts
            ]
            findings = scan_files(root, rel_paths, denylist)

    if args.as_json:
        print(json.dumps({"ok": not findings, "count": len(findings), "findings": findings}, indent=2))
    else:
        if not findings:
            print("secret_scan: PASS (0 findings)")
        else:
            print(f"secret_scan: FAIL ({len(findings)} finding(s))")
            for item in findings:
                print(f"  - {item['source']}:{item['line']} [{item['rule']}] {item['snippet']}")
    return 0 if not findings else 1


if __name__ == "__main__":
    raise SystemExit(main())
