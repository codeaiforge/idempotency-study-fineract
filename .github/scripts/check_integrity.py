#!/usr/bin/env python3
# Copyright 2026 CodeAIForge
# SPDX-License-Identifier: Apache-2.0
"""Integrity guards for the pre-registered study.

1. Protocol freeze: once the tag `prereg-v1` exists, PROTOCOL.md may change only
   by ADDING lines inside section "## 12. Amendments" (before "## 13.").
2. Results are add-only: files under results/ that exist in the base revision
   may not be modified, renamed or deleted.

Usage: check_integrity.py <base-ref> <head-ref>
Exit code 0 = pass, 1 = violation, 2 = usage error.
"""
from __future__ import annotations

import subprocess
import sys

PREREG_TAG = "prereg-v1"
PROTOCOL = "PROTOCOL.md"
AMENDMENTS_START = "## 12. Amendments"
AMENDMENTS_END = "## 13."


def git(*args: str) -> str:
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout


def tag_exists(tag: str) -> bool:
    return subprocess.run(
        ["git", "rev-parse", "-q", "--verify", f"refs/tags/{tag}"], capture_output=True
    ).returncode == 0


def amendment_line_range(text: str) -> tuple[int, int] | None:
    """1-based [start, end) line range of the amendments section in `text`."""
    lines = text.splitlines()
    start = end = None
    for i, line in enumerate(lines, start=1):
        if start is None and line.startswith(AMENDMENTS_START):
            start = i
        elif start is not None and line.startswith(AMENDMENTS_END):
            end = i
            break
    if start is None:
        return None
    return start, (end if end is not None else len(lines) + 1)


def check_protocol_freeze(head: str) -> list[str]:
    if not tag_exists(PREREG_TAG):
        return []
    diff = git("diff", "--unified=0", PREREG_TAG, head, "--", PROTOCOL)
    if not diff:
        return []
    head_text = git("show", f"{head}:{PROTOCOL}")
    section = amendment_line_range(head_text)
    if section is None:
        return [f"{PROTOCOL}: section '{AMENDMENTS_START}' is missing"]
    start, end = section
    errors: list[str] = []
    for line in diff.splitlines():
        if not line.startswith("@@"):
            continue
        # @@ -a[,b] +c[,d] @@
        old_part, new_part = line.split(" ")[1], line.split(" ")[2]
        old_count = int(old_part.split(",")[1]) if "," in old_part else 1
        new_start = int(new_part[1:].split(",")[0])
        new_count = int(new_part.split(",")[1]) if "," in new_part else 1
        if old_count > 0:
            errors.append(f"{PROTOCOL}: lines removed or changed after {PREREG_TAG} ({line})")
            continue
        if new_count and not (start < new_start and new_start + new_count - 1 < end):
            errors.append(
                f"{PROTOCOL}: lines added outside §12 Amendments after {PREREG_TAG} ({line})"
            )
    return errors


def check_results_add_only(base: str, head: str) -> list[str]:
    out = git("diff", "--name-status", "--find-renames", base, head, "--", "results/")
    errors = []
    for line in out.splitlines():
        status, *paths = line.split("\t")
        if status != "A":
            errors.append(f"results/ is add-only: {status} {' -> '.join(paths)}")
    return errors


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print(__doc__, file=sys.stderr)
        return 2
    base, head = argv[1], argv[2]
    errors = check_protocol_freeze(head) + check_results_add_only(base, head)
    for error in errors:
        print(f"::error::{error}")
    if errors:
        return 1
    print("integrity checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
