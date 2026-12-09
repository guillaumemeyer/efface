"""The venue abstracts must not invent a number.

The WOOT abstract restates the preprint's results for a security audience. It
may drop a figure, and it may not introduce one, because a reviewer who
compares the two versions would find a contradiction.
"""

from __future__ import annotations

import re
from pathlib import Path

PAPER = Path(__file__).resolve().parents[1] / "paper"
SHARED = PAPER / "sections" / "00-abstract.tex"
WOOT = PAPER / "venues" / "woot" / "sections" / "00-abstract.tex"

NUMBER = re.compile(r"\d+(?:\.\d+)?")


def numbers(path: Path) -> set[str]:
    text = path.read_text(encoding="utf-8")
    text = re.sub(r"%[^\n]*", "", text)
    return set(NUMBER.findall(text))


def test_woot_abstract_has_no_new_numbers():
    shared = numbers(SHARED)
    woot = numbers(WOOT)

    assert woot - shared == set(), (
        f"numbers only in the WOOT abstract: {sorted(woot - shared)}"
    )


def test_woot_abstract_keeps_the_headline_figures():
    woot = numbers(WOOT)

    for figure in ("0.88", "0.92", "0.81", "0.86", "0.315", "0.80", "0.275", "0.354"):
        assert figure in woot, f"headline figure {figure} is missing from the WOOT abstract"
