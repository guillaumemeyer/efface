"""The shortlist re-score must run on either split."""

from __future__ import annotations

import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

from measure_shortlist import parse_args  # noqa: E402


def test_split_defaults_to_search():
    assert parse_args(["--row", "g1"]).split == "search"


def test_split_accepts_holdout():
    assert parse_args(["--row", "g1", "--split", "holdout"]).split == "holdout"


def test_mlm_device_defaults_to_cpu():
    assert parse_args(["--row", "g1"]).mlm_device == "cpu"
