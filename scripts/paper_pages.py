#!/usr/bin/env python3
"""Report which page each landmark starts on, for page-budget checks.

    python scripts/paper_pages.py paper/build/woot/main.pdf

Prints one line per landmark, then the total page count.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

LANDMARKS = ("References", "Appendix A", "A Prompt")


def page_count(pdf: Path) -> int:
    out = subprocess.run(
        ["pdfinfo", str(pdf)], capture_output=True, text=True, check=True
    ).stdout
    for line in out.splitlines():
        if line.startswith("Pages:"):
            return int(line.split()[1])
    raise SystemExit(f"no page count in pdfinfo output for {pdf}")


def page_text(pdf: Path, page: int) -> str:
    return subprocess.run(
        ["pdftotext", "-f", str(page), "-l", str(page), str(pdf), "-"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if not args:
        print(__doc__)
        return 2
    pdf = Path(args[0])
    if not pdf.is_file():
        raise SystemExit(f"no such file: {pdf}")

    total = page_count(pdf)
    for page in range(1, total + 1):
        text = page_text(pdf, page)
        for landmark in LANDMARKS:
            if landmark in text:
                print(f"{pdf}: '{landmark}' starts on page {page}")
    print(f"{pdf}: {total} pages")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
