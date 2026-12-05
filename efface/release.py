"""Version bumps for a preprint release."""

from __future__ import annotations

import re

__all__ = [
    "format_version",
    "next_version",
    "parse_version",
    "update_citation",
    "update_pyproject",
]

VERSION_RE = re.compile(r"^v?(?P<major>\d+)\.(?P<minor>\d+)\.(?P<patch>\d+)$")


def parse_version(text: str) -> tuple[int, int, int]:
    """Parse ``0.1.0`` or ``v0.1.0`` into a three-part tuple."""
    match = VERSION_RE.match(text.strip())
    if match is None:
        raise ValueError(f"not a version: {text!r}")
    return int(match["major"]), int(match["minor"]), int(match["patch"])


def format_version(version: tuple[int, int, int]) -> str:
    """Join a three-part tuple with dots."""
    return ".".join(str(part) for part in version)


def next_version(current: tuple[int, int, int], bump: str = "minor") -> tuple[int, int, int]:
    """Return the next version. A minor bump is the default."""
    major, minor, patch = current
    if bump == "major":
        return major + 1, 0, 0
    if bump == "minor":
        return major, minor + 1, 0
    if bump == "patch":
        return major, minor, patch + 1
    raise ValueError(f"unknown bump: {bump!r}")


def update_pyproject(text: str, version: str) -> str:
    """Set the ``version`` line of the ``[project]`` table."""
    pattern = re.compile(r'(?m)^version = "[^"]+"$')
    new_text, count = pattern.subn(f'version = "{version}"', text, count=1)
    if count != 1:
        raise ValueError("pyproject.toml has no [project] version line")
    return new_text


def update_citation(text: str, version: str, date: str) -> str:
    """Set ``version`` and ``date-released`` in ``CITATION.cff``."""
    version_re = re.compile(r"(?m)^version: .+$")
    date_re = re.compile(r"(?m)^date-released: .+$")
    new_text, version_count = version_re.subn(f"version: {version}", text, count=1)
    if version_count != 1:
        raise ValueError("CITATION.cff has no version line")
    new_text, date_count = date_re.subn(f"date-released: {date}", new_text, count=1)
    if date_count != 1:
        raise ValueError("CITATION.cff has no date-released line")
    return new_text
