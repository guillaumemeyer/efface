"""The chain tables must carry the floor-failure column."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from build_tables import pairs_float  # noqa: E402


def test_pairs_table_has_the_floor_column():
    data = {
        "row": "g1",
        "chains": [
            {
                "strategy": "instruction_paraphrase@1+synonym_substitution@0.4",
                "removal": 0.878,
                "tpr_at_fpr": 0.061,
                "comet": 0.739,
                "length_ratio": 1.209,
                "below_floor_fraction": 0.315,
            }
        ],
    }
    text = pairs_float(data)
    assert "Below $\\tau$" in text
    assert "0.315" in text
