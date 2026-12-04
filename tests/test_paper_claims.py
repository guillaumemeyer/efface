"""The paper must not carry numbers from before the December rerun.

The 2026-12-01 rerun replaced the detection rates and the control row. The
old values stayed in section 7 for three days, so this test pins them out.
"""

from __future__ import annotations

from pathlib import Path

PAPER = Path(__file__).resolve().parents[1] / "paper"

SUPERSEDED = (
    "0.976$ on G1",
    "$1.000$ on G2",
    "$0.024$ on G1",
    "$0.951$",
    "$0.987$",
)


def test_no_superseded_detection_numbers():
    offenders = []
    for path in sorted(PAPER.rglob("*.tex")):
        text = path.read_text(encoding="utf-8")
        for needle in SUPERSEDED:
            if needle in text:
                offenders.append(f"{path.relative_to(PAPER)}: {needle}")
    assert not offenders, "pre-rerun numbers in the paper: " + ", ".join(offenders)
