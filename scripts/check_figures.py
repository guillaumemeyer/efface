#!/usr/bin/env python3
"""Check that every figure the paper includes exists and is not a placeholder.

A missing figure does not break the LaTeX build, because a placeholder PDF can
sit at the expected path. The build then ships a page that reads "Figure
pending". This script fails instead, so a release cannot carry a placeholder.

Checks:
  1. every ``\\includegraphics`` target resolves under ``paper/``;
  2. no target PDF contains the placeholder sentence.

Run with ``make check-figures``.
"""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

INCLUDE = re.compile(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}")
PENDING = "figure pending"


def tex_sources(paper: Path) -> list[Path]:
    sources = [paper / "main.tex"]
    for folder in ("sections", "appendix"):
        sources.extend(sorted((paper / folder).glob("*.tex")))
    return [path for path in sources if path.exists()]


def include_paths(paper: Path) -> list[Path]:
    """Return every figure path that the paper includes, in source order."""
    found: list[Path] = []
    for source in tex_sources(paper):
        for target in INCLUDE.findall(source.read_text(encoding="utf-8")):
            path = (paper / target).resolve()
            if path not in found:
                found.append(path)
    return found


def pdf_text(pdf: Path) -> str:
    tool = shutil.which("pdftotext")
    if tool is None:
        raise SystemExit("pdftotext is missing. Install poppler-utils.")
    result = subprocess.run(
        [tool, str(pdf), "-"], capture_output=True, check=True, text=True
    )
    return result.stdout


def is_pending(pdf: Path) -> bool:
    return PENDING in pdf_text(pdf).lower()


def check(paper: Path) -> list[str]:
    problems: list[str] = []
    paths = include_paths(paper)
    if not paths:
        problems.append(f"no \\includegraphics found under {paper}")
    for path in paths:
        if not path.exists():
            problems.append(f"missing figure: {path}")
            continue
        if path.suffix.lower() == ".pdf" and is_pending(path):
            problems.append(f"placeholder figure: {path}")
    return problems


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Check that every included figure exists and is not a placeholder."
    )
    parser.add_argument("--paper", default="paper")
    args = parser.parse_args()

    paper = Path(args.paper)
    problems = check(paper)
    paths = include_paths(paper)
    root = paper.resolve().parent
    for path in paths:
        print(f"checked {path.relative_to(root)}")
    if problems:
        for problem in problems:
            print(problem, file=sys.stderr)
        return 1
    print(f"{len(paths)} figures present, none pending")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
