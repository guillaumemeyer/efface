#!/usr/bin/env python3
"""Fail when a table or paragraph spills past the text block.

Tectonic writes ``Overfull \\hbox (88.1pt too wide)`` to ``main.log`` and the
PDF still builds, so a wide table reaches a reader without any alarm. This
check makes the build fail instead.

Usage:
    python scripts/check_layout.py
    python scripts/check_layout.py --log paper/main.log --limit 20
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

PATTERN = re.compile(r"Overfull \\hbox \(([0-9.]+)pt too wide\)")
DEFAULT_LIMIT = 20.0


def overfull_widths(text: str) -> list[float]:
    """Return the width in points of every overfull box in a LaTeX log."""
    return [float(match.group(1)) for match in PATTERN.finditer(text)]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--log", default="paper/main.log")
    parser.add_argument("--limit", type=float, default=DEFAULT_LIMIT)
    args = parser.parse_args()

    log = Path(args.log)
    if not log.is_file():
        raise SystemExit(f"no log at {log}, build the paper first")

    widths = overfull_widths(log.read_text(encoding="utf-8", errors="replace"))
    bad = [width for width in widths if width > args.limit]
    if bad:
        for width in sorted(bad, reverse=True):
            print(f"{log}: overfull box {width:.1f}pt too wide (limit {args.limit}pt)")
        return 1
    print(f"layout clean: no overfull box wider than {args.limit}pt")
    return 0


if __name__ == "__main__":
    sys.exit(main())
