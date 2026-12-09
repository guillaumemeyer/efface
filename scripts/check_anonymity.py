#!/usr/bin/env python3
"""Fail when a paper build carries something that breaks double-blind review.

    python scripts/check_anonymity.py --dir paper/build/woot

Scans what can reach the PDF: the LaTeX sources, and only the bibliography
entries the sources actually cite. An uncited entry is never typeset, so it
cannot leak.

PDFs and images are skipped, because a binary match says nothing useful.
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

PATTERNS = (
    "Meyer",
    "guillaumemeyer",
    "watermarks-remover",
    "0009-0006-4683-3704",
    "orcid.org",
    "@outlook.com",
    "github.com/guillaumemeyer",
)

TEXT_SUFFIXES = {".tex", ".sty", ".cls", ".txt"}
CITE = re.compile(r"\\cite[a-z]*\*?(?:\[[^\]]*\])*\{([^}]*)\}")
ENTRY = re.compile(r"@\w+\{([^,]+),")


def text_files(root: Path, suffixes: set[str]) -> list[Path]:
    return sorted(
        path
        for path in root.rglob("*")
        if path.is_file() and path.suffix.lower() in suffixes
    )


def cited_keys(root: Path) -> set[str]:
    keys: set[str] = set()
    for path in text_files(root, {".tex"}):
        text = path.read_text(encoding="utf-8", errors="replace")
        for group in CITE.findall(text):
            keys.update(key.strip() for key in group.split(",") if key.strip())
    return keys


def bib_blocks(text: str) -> list[tuple[str, str]]:
    """Split a .bib file into (key, block) pairs."""
    blocks: list[tuple[str, str]] = []
    current: list[str] = []
    key = ""
    for line in text.splitlines():
        match = ENTRY.match(line.strip())
        if match:
            if key:
                blocks.append((key, "\n".join(current)))
            key = match.group(1).strip()
            current = [line]
        elif key:
            current.append(line)
    if key:
        blocks.append((key, "\n".join(current)))
    return blocks


def scan(text: str, label: str) -> list[str]:
    found: list[str] = []
    for number, line in enumerate(text.splitlines(), start=1):
        if line.lstrip().startswith("%"):
            continue
        for pattern in PATTERNS:
            if pattern in line:
                found.append(f"{label}:{number}: {pattern}: {line.strip()[:80]}")
                break
    return found


def hits(root: Path) -> list[str]:
    found: list[str] = []
    for path in text_files(root, TEXT_SUFFIXES):
        found += scan(path.read_text(encoding="utf-8", errors="replace"),
                      str(path.relative_to(root)))

    # Only a cited entry reaches the PDF, so only a cited entry can leak.
    keys = cited_keys(root)
    for path in text_files(root, {".bib"}):
        text = path.read_text(encoding="utf-8", errors="replace")
        for key, block in bib_blocks(text):
            if key in keys:
                found += scan(block, f"{path.relative_to(root)}[{key}]")
    return found


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dir", type=Path, required=True, help="built paper directory")
    args = parser.parse_args(argv)

    if not args.dir.is_dir():
        raise SystemExit(f"no such directory: {args.dir}")

    found = hits(args.dir)
    if found:
        for line in found:
            print(line)
        print(f"anonymity: {len(found)} hit(s) in {args.dir}")
        return 1

    print(f"anonymity clean: {args.dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
