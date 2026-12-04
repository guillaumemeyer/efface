"""Audit sampling rules (R4): the headroom sample and the off-beam pair set."""

from __future__ import annotations

import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

from run_audits import false_skip_sample, off_beam_candidates  # noqa: E402


def skip(strategy: str, rule: str = "headroom") -> dict:
    return {
        "event": "skipped",
        "strategy": strategy,
        "rule": rule,
        "detail": "predicted 0.690 < 0.700",
    }


def evaluated(strategy: str, preservation: float) -> dict:
    return {
        "event": "evaluated",
        "strategy": strategy,
        "removal": 0.5,
        "preservation": preservation,
    }


def test_sample_is_ten_percent_of_refusals_when_smaller_than_the_cap():
    events = [skip(f"a@1+b{i}@1") for i in range(100)] + [skip("x@1+y@1", rule="floor")]
    sample = false_skip_sample(events, sample_cap=30, fraction=0.10)
    assert len(sample) == 10
    assert all(event["rule"] == "headroom" for event in sample)


def test_sample_is_capped_at_thirty():
    events = [skip(f"a@1+b{i}@1") for i in range(1_000)]
    assert len(false_skip_sample(events, sample_cap=30, fraction=0.10)) == 30


def test_sample_is_deterministic():
    events = [skip(f"a@1+b{i}@1") for i in range(100)]
    first = [event["strategy"] for event in false_skip_sample(events, 30, 0.10)]
    second = [event["strategy"] for event in false_skip_sample(events, 30, 0.10)]
    assert first == second


def test_off_beam_skips_measured_pairs_and_ranks_by_additive_prediction():
    summary = {
        "operating_intensity": {"first": 1.0, "second": 0.5, "third": 1.0},
        "beams": {"2": ["first@1+second@0.5"]},
    }
    events = [
        evaluated("first@1", 0.90),
        evaluated("second@0.5", 0.85),
        evaluated("third@1", 0.80),
    ]
    candidates = off_beam_candidates(events, summary, {"first@1+second@0.5"}, limit=20)
    slugs = [entry["strategy"] for entry in candidates]
    assert "first@1+second@0.5" not in slugs
    assert len(slugs) == len(set(slugs))
    assert candidates[0]["predicted_S"] >= candidates[-1]["predicted_S"]


def test_off_beam_returns_at_most_the_limit():
    summary = {
        "operating_intensity": {f"t{i}": 1.0 for i in range(6)},
        "beams": {"2": []},
    }
    events = [evaluated(f"t{i}@1", 0.9) for i in range(6)]
    assert len(off_beam_candidates(events, summary, set(), limit=20)) == 20


def test_off_beam_ignores_tactics_without_an_operating_intensity():
    summary = {
        "operating_intensity": {"first": 1.0, "none": None},
        "beams": {"2": []},
    }
    events = [evaluated("first@1", 0.9)]
    assert off_beam_candidates(events, summary, set(), limit=20) == []
