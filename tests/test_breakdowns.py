"""Floor re-application, domain slices, and token buckets (W3.7, W3.8)."""

from __future__ import annotations

import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

from build_breakdowns import choose, length_bucket, summarise  # noqa: E402


def rows(*removed: bool, comet: float = 0.9) -> list[dict]:
    return [
        {
            "removed": flag,
            "pvalue": 0.001 if flag else 0.9,
            "comet": comet,
            "bertscore": 0.9,
            "S": comet,
            "length_ratio": 1.0,
            "edit_rate": 0.1,
        }
        for flag in removed
    ]


def test_summarise_counts_removal_and_tpr_at_one_percent():
    summary = summarise(rows(True, True, False, False), fpr=0.01)
    assert summary["n"] == 4
    assert summary["removal"] == 0.5
    assert summary["tpr_at_fpr"] == 0.5
    assert summary["comet"] == 0.9


def test_choose_drops_chains_below_the_floor_then_takes_removal():
    candidates = [
        {"strategy": "a", "removal": 0.95, "S": 0.70},
        {"strategy": "b", "removal": 0.80, "S": 0.82},
        {"strategy": "c", "removal": 0.85, "S": 0.79},
    ]
    assert choose(candidates, tau=0.80, epsilon=0.02)["strategy"] == "c"
    assert choose(candidates, tau=0.84, epsilon=0.02)["strategy"] == "b"
    assert choose(candidates, tau=0.90, epsilon=0.01) is None


def test_length_bucket_boundaries():
    assert length_bucket(149) == "150-249"
    assert length_bucket(249) == "150-249"
    assert length_bucket(250) == "250-349"
    assert length_bucket(349) == "250-349"
    assert length_bucket(350) == "350+"
    assert length_bucket(None) is None


def test_summarise_reports_the_share_below_the_floor():
    summary = summarise(rows(True, True, False, False), fpr=0.01, tau=0.95)
    assert summary["below_floor_fraction"] == 1.0
