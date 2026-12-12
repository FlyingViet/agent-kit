#!/usr/bin/env python3
"""Mine git history and instruction files for recurring fix churn and prose bloat.

Surfaces high-signal candidates to turn into deterministic gates (skills/retro-to-gate).
Zero external dependencies (Python 3 stdlib only).
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path
from typing import Any

FIX_COMMIT_RE = re.compile(r"(?i)\b(fix(?:e[ds])?|bug|hotfix|revert|regression|broken|crash|flake|flaky|leak|stall)\b")
PROSE_FILES = ["AGENTS.md", "CLAUDE.md", ".github/copilot-instructions.md"]
DEFAULT_PROSE_CAP = 150


def mine_repo(
    root: Path,
    limit: int = 100,
    min_fix_hits: int = 2,
    prose_cap: int = DEFAULT_PROSE_CAP,
) -> dict[str, Any]:
    root = root.resolve()
    fix_commits = 0
    total_commits = 0
    file_fix_counts: Counter[str] = Counter()
    keyword_counts: Counter[str] = Counter()

    proc = subprocess.run(
        ["git", "log", f"-n{limit}", "--name-only", "--pretty=format:COMMIT\t%h\t%s"],
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode == 0 and proc.stdout.strip():
        in_fix_commit = False
        for raw_line in proc.stdout.splitlines():
            line = raw_line.strip()
            if not line:
                continue
            if line.startswith("COMMIT\t"):
                total_commits += 1
                parts = line.split("\t", 2)
                subject = parts[2] if len(parts) == 3 else ""
                hits = FIX_COMMIT_RE.findall(subject)
                in_fix_commit = bool(hits)
                if in_fix_commit:
                    fix_commits += 1
                    for kw in {h.lower() for h in hits}:
                        keyword_counts[kw] += 1
            elif in_fix_commit:
                file_fix_counts[line] += 1

    hot_files = [
        {"file": path, "fix_commits": count}
        for path, count in file_fix_counts.most_common(15)
        if count >= min_fix_hits
    ]

    prose_warnings: list[dict[str, Any]] = []
    for rel in PROSE_FILES:
        path = root / rel
        if not path.is_file():
            continue
        lines = len(path.read_text(encoding="utf-8", errors="ignore").splitlines())
        if lines > prose_cap:
            prose_warnings.append({"file": rel, "lines": lines, "cap": prose_cap})

    recommendations: list[str] = []
    for entry in hot_files[:5]:
        recommendations.append(
            f"Add a deterministic regression check or invariant test for '{entry['file']}' "
            f"(hit by {entry['fix_commits']} fix/revert commits)."
        )
    for pw in prose_warnings:
        recommendations.append(
            f"Prune '{pw['file']}' ({pw['lines']} lines > {pw['cap']} cap) by moving recurring "
            "rules into automated checks or skills/."
        )

    return {
        "ok": True,
        "commits_scanned": total_commits,
        "fix_commits": fix_commits,
        "top_failure_keywords": dict(keyword_counts.most_common(8)),
        "hot_fix_files": hot_files,
        "prose_bloat": prose_warnings,
        "recommendations": recommendations,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Mine git history for gate candidates and prose bloat")
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--limit", type=int, default=100)
    parser.add_argument("--min-hits", type=int, default=2)
    parser.add_argument("--prose-cap", type=int, default=DEFAULT_PROSE_CAP)
    parser.add_argument("--json", dest="as_json", action="store_true")
    args = parser.parse_args(argv)

    report = mine_repo(args.root, limit=args.limit, min_fix_hits=args.min_hits, prose_cap=args.prose_cap)
    if args.as_json:
        print(json.dumps(report, indent=2))
    else:
        print(
            f"retro_mine: scanned {report['commits_scanned']} commit(s), "
            f"{report['fix_commits']} fix/revert commit(s)"
        )
        if report["hot_fix_files"]:
            print("Hot fix-churn files (gate candidates):")
            for item in report["hot_fix_files"]:
                print(f"  - {item['file']}: {item['fix_commits']} fix commits")
        else:
            print("Hot fix-churn files: none above threshold")
        if report["prose_bloat"]:
            print("Prose bloat warnings:")
            for pw in report["prose_bloat"]:
                print(f"  - {pw['file']}: {pw['lines']}/{pw['cap']} lines")
        if report["recommendations"]:
            print("Recommended actions:")
            for rec in report["recommendations"]:
                print(f"  * {rec}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
