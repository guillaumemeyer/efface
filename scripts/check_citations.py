#!/usr/bin/env python3
"""Check that every bibliography entry resolves.

    python scripts/check_citations.py --bib paper/refs.bib

WOOT desk-rejects papers with fabricated references, so every entry needs a
live target. An entry is checked through its DOI when it has one, and through
its URL otherwise. An entry with neither is reported as unverifiable.

Exit code 1 when an entry fails to resolve or has nothing to resolve.
"""

from __future__ import annotations

import argparse
import re
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

ENTRY = re.compile(r"@(\w+)\{([^,]+),", re.MULTILINE)
TIMEOUT = 20
UA = "Mozilla/5.0 (citation check; efface)"


@dataclass
class Entry:
    key: str
    kind: str
    target: str
    source: str



def target_of(block: str) -> tuple[str, str]:
    """Return the most authoritative live target for one entry."""
    doi = re.search(r"\bdoi\s*=\s*[\{\"]([^}\"]+)", block, re.IGNORECASE)
    if doi:
        value = doi.group(1).replace("https://doi.org/", "").strip()
        return f"https://doi.org/{value}", "doi"

    url = re.search(r"\\url\{([^}]+)\}", block)
    if url:
        return url.group(1).strip(), "url"

    href = re.search(r"\\href\{([^}]+)\}", block)
    if href:
        return href.group(1).strip(), "url"

    url = re.search(r"\burl\s*=\s*[\{\"]([^}\"]+)", block, re.IGNORECASE)
    if url:
        return url.group(1).strip(), "url"

    eprint = re.search(r"\beprint\s*=\s*[\{\"]?([\w./-]+)", block, re.IGNORECASE)
    if eprint and "arxiv" in block.lower():
        return f"https://arxiv.org/abs/{eprint.group(1).strip()}", "arxiv"

    return "", "none"


def parse(path: Path) -> list[Entry]:
    text = path.read_text(encoding="utf-8")
    starts = [(m.start(), m.group(1), m.group(2).strip()) for m in ENTRY.finditer(text)]
    entries: list[Entry] = []
    for index, (offset, kind, key) in enumerate(starts):
        end = starts[index + 1][0] if index + 1 < len(starts) else len(text)
        block = text[offset:end]
        target, source = target_of(block)
        entries.append(Entry(key, kind, target, source))
    return entries


def resolves(entry: Entry) -> tuple[Entry, str]:
    if not entry.target:
        return entry, "NO-TARGET"
    request = urllib.request.Request(entry.target, method="GET", headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            return entry, f"OK {response.status}"
    except urllib.error.HTTPError as error:
        # 403 and 429 mean the site answered; the link exists.
        if error.code in (403, 429):
            return entry, f"OK {error.code} (blocked)"
        return entry, f"FAIL {error.code}"
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        return entry, f"FAIL {type(error).__name__}"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bib", type=Path, default=Path("paper/refs.bib"))
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args(argv)

    entries = parse(args.bib)
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        results = list(pool.map(resolves, entries))

    failures = 0
    for entry, status in sorted(results, key=lambda pair: pair[0].key):
        mark = "ok " if status.startswith("OK") else "!! "
        if not status.startswith("OK"):
            failures += 1
        print(f"{mark}{entry.key:<28} {entry.source:<5} {status}")

    print(f"\n{len(results)} entries, {failures} problem(s)")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
