#!/usr/bin/env python3
"""Assemble one paper build for a venue.

The paper has one body and one copy of each section. A venue adds only what
differs: the preamble, and any file it overrides.

    python scripts/bundle_paper.py --venue arxiv
    python scripts/bundle_paper.py --venue woot --out paper/build/woot

The result holds a ``main.tex`` that is the venue preamble followed by
``\\input{body}``. Compile it from inside the bundle, so every relative include
resolves against the bundle and never against ``paper/``.
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PAPER = REPO_ROOT / "paper"

# Shared files and directories. A venue may override any of them.
SHARED = ("body.tex", "refs.bib", "sections", "appendix", "tables", "figures")

# Repository notes that do not belong in a build.
EXCLUDED = ("figures/README.md",)


class MissingVenue(Exception):
    """The venue directory does not exist."""


def _copy_shared(paper: Path, out: Path) -> None:
    for name in SHARED:
        source = paper / name
        if not source.exists():
            continue
        if source.is_dir():
            shutil.copytree(source, out / name, dirs_exist_ok=True)
        else:
            shutil.copy2(source, out / name)
    for name in EXCLUDED:
        stale = out / name
        if stale.exists():
            stale.unlink()


def _apply_overlay(overlay: Path, out: Path) -> None:
    """Copy the venue layer over the shared tree, skipping its preamble."""
    for item in overlay.iterdir():
        if item.name == "preamble.tex":
            continue
        target = out / item.name
        if item.is_dir():
            shutil.copytree(item, target, dirs_exist_ok=True)
        else:
            shutil.copy2(item, target)


def build(paper: Path, venue: str, out: Path) -> Path:
    """Write one build directory and return the path to its main.tex."""
    overlay = paper / "venues" / venue
    if not overlay.is_dir():
        raise MissingVenue(venue)
    preamble = overlay / "preamble.tex"
    if not preamble.is_file():
        raise MissingVenue(f"{venue}/preamble.tex")

    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)

    _copy_shared(paper, out)
    _apply_overlay(overlay, out)

    main = out / "main.tex"
    main.write_text(preamble.read_text() + "\n\\input{body}\n")
    return main


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--venue", default="arxiv", help="directory under paper/venues/")
    parser.add_argument("--paper", type=Path, default=DEFAULT_PAPER)
    parser.add_argument("--out", type=Path, help="default: paper/build/<venue>")
    args = parser.parse_args(argv)

    out = args.out or args.paper / "build" / args.venue
    try:
        main_tex = build(args.paper, args.venue, out)
    except MissingVenue as error:
        print(f"bundle_paper: no such venue: {error}", file=sys.stderr)
        return 2

    print(main_tex)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
