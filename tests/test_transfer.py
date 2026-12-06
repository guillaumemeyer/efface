from __future__ import annotations

import pytest

from efface.evaluate.transfer import (
    mcnemar_exact,
    normalised_removal,
    paired_delta,
    spearman,
)


def test_normalised_removal_uses_only_the_available_signal():
    assert normalised_removal(control=0.04, observed=0.52) == pytest.approx(0.5, abs=1e-6)


def test_normalised_removal_rejects_a_control_with_no_signal_left():
    with pytest.raises(ValueError, match="no signal"):
        normalised_removal(control=1.0, observed=0.5)


def test_spearman_is_one_for_a_monotone_pair():
    assert spearman([1, 2, 3], [10, 20, 30]) == pytest.approx(1.0)


def test_spearman_is_minus_one_for_a_reversed_pair():
    assert spearman([1, 2, 3], [3, 2, 1]) == pytest.approx(-1.0)


def test_spearman_breaks_ties_by_average_rank():
    assert spearman([1, 1, 2], [1, 1, 2]) == pytest.approx(1.0)


def test_paired_delta_uses_only_shared_prompts():
    arm = [("p1", True), ("p1", False), ("p2", True)]
    base = [("p1", False), ("p2", True), ("p3", True)]
    delta, low, high = paired_delta(arm, base, n_resamples=200)
    # p1: arm 0.5 vs base 0.0 -> +0.5; p2: 1.0 vs 1.0 -> 0.0; mean +0.25
    assert delta == pytest.approx(0.25)
    assert low <= delta <= high


def test_mcnemar_is_one_without_disagreement():
    assert mcnemar_exact([(True, True), (False, False)]) == pytest.approx(1.0)


def test_mcnemar_ignores_concordant_documents():
    # Ten concordant documents do not change the exact test.
    pairs = [(True, True)] * 5 + [(False, False)] * 5 + [(True, False)] * 1
    assert mcnemar_exact(pairs) == pytest.approx(1.0)


def test_mcnemar_uses_the_two_sided_exact_binomial():
    # Three documents switch one way only: 2 * P(X <= 0) = 2 / 8.
    pairs = [(True, False)] * 3
    assert mcnemar_exact(pairs) == pytest.approx(0.25)


def test_mcnemar_matches_the_balanced_case():
    # Six switches each way give the largest p-value, 1.0.
    pairs = [(True, False)] * 6 + [(False, True)] * 6
    assert mcnemar_exact(pairs) == pytest.approx(1.0)


def test_mcnemar_rejects_an_empty_pair_set():
    with pytest.raises(ValueError, match="empty"):
        mcnemar_exact([])


def test_transfer_cells_account_for_every_document():
    """Every cell must name a denominator that the counters can add up to."""
    import json
    from pathlib import Path

    report = json.loads(
        (Path(__file__).resolve().parents[1] / "results/transfer/report.json").read_text()
    )
    for arm, payload in report["arms"].items():
        for cell, data in payload["cells"].items():
            assert data["scored"] + data["failed_documents"] == data["n_documents"], (
                arm,
                cell,
                data["scored"],
                data["failed_documents"],
                data["n_documents"],
            )
