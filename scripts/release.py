#!/usr/bin/env python3
"""Cut a preprint release: bump the version, commit, and create the tag.

Usage:
    python scripts/release.py --dry-run
    python scripts/release.py            # minor bump, commit, tag
    python scripts/release.py --patch
    python scripts/release.py --major

The script does not push. It prints the push command.
"""

from __future__ import annotations

import argparse
import datetime as dt
import subprocess
import sys
from pathlib import Path

from efface.release import (
    format_version,
    next_version,
    parse_version,
    update_citation,
    update_pyproject,
)

ROOT = Path(__file__).resolve().parent.parent
TRACKED = ("pyproject.toml", "CITATION.cff")


def run(*args: str) -> str:
    result = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, check=True)
    return result.stdout.strip()


def latest_tag() -> str | None:
    """Return the highest ``vX.Y.Z`` tag, or None when the repository has none."""
    tags = run("git", "tag", "--list", "v*").splitlines()
    versions: list[tuple[int, int, int]] = []
    for tag in tags:
        tag = tag.strip()
        if not tag:
            continue
        try:
            versions.append(parse_version(tag))
        except ValueError:
            continue
    if not versions:
        return None
    return format_version(max(versions))


def require_clean_main() -> None:
    """Stop when the branch is not main, or when the version files have edits."""
    branch = run("git", "rev-parse", "--abbrev-ref", "HEAD")
    if branch != "main":
        sys.exit(f"not on main, the branch is {branch}")
    dirty = run("git", "status", "--porcelain", "--", *TRACKED)
    if dirty:
        sys.exit("the version files have uncommitted edits:\n" + dirty)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--major", action="store_true", help="bump the major version")
    group.add_argument("--minor", action="store_true", help="bump the minor version, the default")
    group.add_argument("--patch", action="store_true", help="bump the patch version")
    parser.add_argument("--dry-run", action="store_true", help="print the plan and write nothing")
    args = parser.parse_args(argv)

    kind = "major" if args.major else "patch" if args.patch else "minor"
    current = latest_tag() or "0.0.0"
    version = format_version(next_version(parse_version(current), kind))
    tag = f"v{version}"
    today = dt.date.today().isoformat()

    pyproject = ROOT / "pyproject.toml"
    citation = ROOT / "CITATION.cff"
    new_pyproject = update_pyproject(pyproject.read_text(), version)
    new_citation = update_citation(citation.read_text(), version, today)

    print(f"bump {kind}: {current} -> {version}")
    print(f'pyproject.toml: version = "{version}"')
    print(f"CITATION.cff: version: {version}, date-released: {today}")

    if args.dry_run:
        print("dry run: no file written, no commit, no tag")
        return 0

    require_clean_main()
    pyproject.write_text(new_pyproject)
    citation.write_text(new_citation)
    run("git", "add", *TRACKED)
    run("git", "commit", "-m", f"Release {tag}")
    run("git", "tag", "-a", tag, "-m", f"EFFACE preprint {tag}")
    print(f"created tag {tag}. Publish it with:")
    print(f"  git push origin main && git push origin {tag}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
