"""Split-half calibration of the fitted null."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from check_null_calibration import split_half  # noqa: E402


def test_split_half_reports_both_halves():
    documents = [
        {"doc_id": f"null-{i}", "score": 0.48 + 0.02 * (i % 3), "n_eff": 4000}
        for i in range(40)
    ]
    result = split_half(documents, tau=0.05)
    assert {
        "fit_documents",
        "test_documents",
        "fpr_at_05",
        "fpr_at_01",
    } <= set(result)
    assert result["fit_documents"] + result["test_documents"] == 40
    assert 0.0 <= result["fpr_at_05"] <= 1.0
