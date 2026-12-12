#!/usr/bin/env python3
"""Validate that a PR description or task handoff has verifiable DONE WHEN criteria."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

SECTION_RE = re.compile(r"(?im)^#{1,3}\s*(?:done\s+when|verification|exit\s+criteria)\b")
HEADING_RE = re.compile(r"(?m)^#{1,3}\s+")
BULLET_RE = re.compile(r"^\s*(?:[-*]|\d+[.)])\s+(?:\[[ xX]\]\s*)?(.+)$")
EVIDENCE_HINTS = re.compile(
    r"(?i)(`[^`]+`|pass(?:es|ed|ing)?|exit\s*0|\b\d+\s*/\s*\d+\b|sha|commit|http|curl|pytest|unittest|verify|test|build|lint|clean|0\s+(?:errors|failures|findings))"
)
VAGUE_ONLY = re.compile(
    r"(?i)^(?:looks?\s+good|works?\s+(?:well|as\s+expected)|done|finished|completed|fixed|cleaned\s+up|lgtm)\.?$"
)


def validate_handoff(markdown: str) -> dict[str, object]:
    errors: list[str] = []
    match = SECTION_RE.search(markdown)
    if not match:
        return {
            "ok": False,
            "items": [],
            "errors": ["Missing '## Done When' or '## Verification' section."],
        }

    body_start = match.end()
    next_heading = HEADING_RE.search(markdown, pos=body_start)
    section_body = markdown[body_start : next_heading.start() if next_heading else len(markdown)]

    items: list[str] = []
    for line in section_body.splitlines():
        b = BULLET_RE.match(line)
        if b:
            items.append(b.group(1).strip())

    if not items:
        errors.append("DONE WHEN section must contain at least one concrete bullet item.")
    else:
        for idx, item in enumerate(items, start=1):
            if VAGUE_ONLY.match(item):
                errors.append(f"Item {idx} is too vague ('{item}'); specify an observable check.")
            elif not EVIDENCE_HINTS.search(item):
                errors.append(
                    f"Item {idx} lacks a concrete command, metric, or pass condition: '{item}'"
                )

    return {"ok": not errors, "items": items, "errors": errors}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate DONE WHEN section in markdown")
    parser.add_argument("file", nargs="?", type=Path, help="Markdown file (reads stdin if omitted)")
    parser.add_argument("--json", dest="as_json", action="store_true")
    args = parser.parse_args(argv)

    text = args.file.read_text(encoding="utf-8") if args.file else sys.stdin.read()
    result = validate_handoff(text)
    if args.as_json:
        print(json.dumps(result, indent=2))
    else:
        if result["ok"]:
            print(f"done_when_check: PASS ({len(result['items'])} verifiable item(s))")
        else:
            print("done_when_check: FAIL")
            for err in result["errors"]:
                print(f"  - {err}")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
