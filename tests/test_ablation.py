"""Ablation report: rank correlation and removal deltas (W3.10)."""

from __future__ import annotations

import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

from build_ablation import average_ranks, chain_display, spearman  # noqa: E402


def test_average_ranks_breaks_ties_by_averaging():
    assert average_ranks([0.9, 0.8, 0.9]) == [2.5, 1.0, 2.5]


def test_spearman_is_one_for_a_monotone_increase():
    assert spearman([0.1, 0.2, 0.3], [0.4, 0.5, 0.6]) == 1.0


def test_spearman_is_minus_one_for_a_monotone_decrease():
    assert spearman([0.1, 0.2, 0.3], [0.6, 0.5, 0.4]) == -1.0


def test_chain_display_omits_a_unit_intensity():
    assert chain_display("instruction_paraphrase@1+synonym_substitution@0.4") == (
        "Instruction paraphrase + Synonym substitution 0.4"
    )
