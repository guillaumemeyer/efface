"""One decision rule for p-value detectors and ternary vendor detectors."""

from __future__ import annotations

import pytest

from efface.detect.base import DetectorScore
from efface.evaluate.stats import score_is_removed


def _score(*, pvalue=None, verdict=None, detector="test"):
    return DetectorScore(
        pvalue=pvalue, score=None, key=42, detector=detector, verdict=verdict
    )


def test_verdict_not_watermarked_counts_as_removed():
    assert score_is_removed(_score(verdict="not_watermarked")) is True


def test_verdict_watermarked_counts_as_kept():
    assert score_is_removed(_score(verdict="watermarked")) is False


def test_undecided_verdict_raises():
    with pytest.raises(ValueError, match="undecided"):
        score_is_removed(_score(verdict="undecided"))


def test_pvalue_path_is_unchanged():
    assert score_is_removed(_score(pvalue=0.5), alpha=0.05) is True
    assert score_is_removed(_score(pvalue=0.01), alpha=0.05) is False


def test_missing_pvalue_and_verdict_raises():
    with pytest.raises(ValueError, match="neither"):
        score_is_removed(_score())


def test_unknown_verdict_raises():
    with pytest.raises(ValueError, match="unknown verdict"):
        score_is_removed(_score(verdict="maybe"))
