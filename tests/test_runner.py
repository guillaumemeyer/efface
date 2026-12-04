"""Corpus scorer: aggregation, caching, and the budget guard."""

from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

from efface.search.runner import CorpusScorer, Document, SearchBudgetExceeded


class FakeExecutor:
    def __init__(self) -> None:
        self.calls = 0

    def run(self, text, steps, *, doc_id=""):
        self.calls += 1
        suffix = "+".join(f"{tactic}@{level}" for tactic, level in steps)
        return SimpleNamespace(text=f"{text} {suffix}")


class FakeDetector:
    """High p-value means the watermark is gone, which is `removed`."""

    def score(self, text, key):
        return SimpleNamespace(pvalue=0.9 if "removable" in text else 0.01)


class FakeMetric:
    def __init__(self, value: float) -> None:
        self.value = value

    def score(self, pairs):
        return [self.value for _ in pairs]


DOCUMENTS = [
    Document("d1", "p1", "news", 3, "removable one"),
    Document("d2", "p1", "news", 42, "removable two"),
    Document("d3", "p2", "news", 3, "clean three"),
]

STRATEGY = (("typo_noise", 0.05),)


def scorer(tmp_path, **overrides):
    executor = FakeExecutor()
    instance = CorpusScorer(
        DOCUMENTS,
        executor=executor,
        detector=FakeDetector(),
        bert=FakeMetric(0.9),
        comet=FakeMetric(0.9),
        output=tmp_path / "measurements.jsonl",
        price_in_per_mtok=1.0,
        price_out_per_mtok=2.0,
        calls_per_tactic={"typo_noise": 1},
        log=lambda message: None,
        **overrides,
    )
    return instance, executor


def test_measurement_aggregates_documents_and_prompts(tmp_path):
    instance, _ = scorer(tmp_path)
    measurement = instance(STRATEGY)
    assert measurement.n_documents == 3
    assert measurement.n_prompts == 2
    assert measurement.removal == pytest.approx(2 / 3)
    assert measurement.preservation == pytest.approx(0.9)


def test_appends_one_row_and_reuses_it(tmp_path):
    instance, executor = scorer(tmp_path)
    instance(STRATEGY)
    instance(STRATEGY)
    assert executor.calls == 3
    lines = (tmp_path / "measurements.jsonl").read_text().splitlines()
    assert len(lines) == 1
    row = json.loads(lines[0])
    assert row["strategy"] == [{"tactic": "typo_noise", "intensity": 0.05}]
    assert row["n_documents"] == 3
    assert row["estimated_cost_usd"] > 0


def test_new_measurement_limit_stops_before_the_next_strategy(tmp_path):
    instance, _ = scorer(tmp_path, max_new_measurements=1)
    instance(STRATEGY)
    with pytest.raises(SearchBudgetExceeded):
        instance((("typo_noise", 0.1),))


def test_cost_cap_stops_before_the_next_strategy(tmp_path):
    instance, _ = scorer(tmp_path, max_cost_usd=1e-12)
    instance(STRATEGY)
    with pytest.raises(SearchBudgetExceeded):
        instance((("typo_noise", 0.1),))


def test_document_subsample_keeps_whole_prompts_balanced_across_domains():
    from efface.search.runner import limit_by_prompt

    domains = ["news", "long_form_qa", "creative_writing", "markmywords"]
    documents = [
        Document(
            f"d-{prompt}-{key}",
            f"p{prompt}",
            domains[prompt % len(domains)],
            key,
            "text",
        )
        for prompt in range(100)
        for key in (3, 42, 1234)
    ]
    chosen = limit_by_prompt(documents, 240)
    assert len(chosen) == 240
    assert len({document.prompt_id for document in chosen}) == 80
    assert {
        domain: sum(1 for document in chosen if document.domain == domain)
        for domain in domains
    } == {domain: 60 for domain in domains}


def test_document_output_records_one_row_per_document(tmp_path):
    instance, _ = scorer(tmp_path, document_output=tmp_path / "documents.jsonl")
    instance(STRATEGY)
    rows = [
        json.loads(line)
        for line in (tmp_path / "documents.jsonl").read_text().splitlines()
        if line.strip()
    ]
    assert len(rows) == 3
    assert [row["doc_id"] for row in rows] == ["d1", "d2", "d3"]
    assert rows[0]["removed"] is True
    assert rows[2]["removed"] is False
    assert rows[0]["S"] == pytest.approx(0.9)
    assert rows[0]["domain"] == "news"
    assert rows[0]["length_ratio"] > 0


def test_payment_required_stops_the_run_instead_of_marking_documents_failed(tmp_path):
    from efface.attacks.client import PaymentRequiredError

    class BankruptExecutor:
        def run(self, text, steps, *, doc_id=""):
            raise PaymentRequiredError("balance exhausted")

    instance = CorpusScorer(
        DOCUMENTS,
        executor=BankruptExecutor(),
        detector=FakeDetector(),
        bert=FakeMetric(0.9),
        comet=FakeMetric(0.9),
        output=tmp_path / "measurements.jsonl",
        log=lambda message: None,
    )
    with pytest.raises(PaymentRequiredError):
        instance(STRATEGY)
