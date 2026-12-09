#!/usr/bin/env python3
"""Report the page span of each section, for a page-budget check.

    python scripts/section_spans.py paper/build/woot/main.pdf

Reads the PDF text, finds each numbered section heading, and prints the page
where it starts. Use it to see which section pays for an overrun.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

# A heading such as "3 Attack catalogue" at the start of a line.
HEADING = re.compile(r"^(\d{1,2})\s+([A-Z][^\n]{3,60})$", re.MULTILINE)


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if not args:
        print(__doc__)
        return 2
    pdf = Path(args[0])
    if not pdf.is_file():
        raise SystemExit(f"no such file: {pdf}")

    info = subprocess.run(
        ["pdfinfo", str(pdf)], capture_output=True, text=True, check=True
    ).stdout
    total = int(next(line.split()[1] for line in info.splitlines()
                     if line.startswith("Pages:")))

    seen: dict[int, str] = {}
    for page in range(1, total + 1):
        text = subprocess.run(
            ["pdftotext", "-f", str(page), "-l", str(page), str(pdf), "-"],
            capture_output=True, text=True, check=True,
        ).stdout
        for number, title in HEADING.findall(text):
            index = int(number)
            if index not in seen and index <= 20:
                seen[index] = f"p{page}: {title.strip()}"

    for index in sorted(seen):
        print(f"{index:>2}  {seen[index]}")
    print(f"    {total} pages total")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
