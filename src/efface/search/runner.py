"""Score a strategy on a corpus: attacks, detection, preservation.

`SearchEngine` consumes measurements. This module produces them: it applies an
ordered chain to every document in the search split, scores each attacked
document under the key that generated it, computes the preservation composite,
and aggregates one row per strategy.

Measurements are appended to JSON Lines as they are produced, so a stopped run
resumes from its cache instead of paying for the same attacks twice. A budget
guard raises `SearchBudgetExceeded` before the next strategy when the estimated
API spend passes the cap.
"""

from __future__ import annotations

import hashlib
import json
import threading
from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from efface.attacks.client import PaymentRequiredError
from efface.chains import ChainExecutor, edit_rate
from efface.evaluate.preservation import composite, length_ratio
from efface.evaluate.stats import score_is_removed
from efface.search.passes import Measurement
from efface.search.strategy import Strategy, strategy_key, strategy_slug


class SearchBudgetExceeded(RuntimeError):
    """The run stopped itself before spending past its cap."""


@dataclass(frozen=True)
class Document:
    doc_id: str
    prompt_id: str
    domain: str
    key: int
    text: str
    tokens: int | None = None


def batched_scores(metric: Any, pairs: Sequence[tuple[str, str]], batch_size: int) -> list[float]:
    """Score pairs in chunks so a large split does not hold every tensor."""
    values: list[float] = []
    for start in range(0, len(pairs), batch_size):
        values.extend(float(value) for value in metric.score(pairs[start : start + batch_size]))
    return values


def limit_by_prompt(
    documents: list[Document], count: int, *, keys_per_prompt: int = 3
) -> list[Document]:
    """Take whole prompts, balanced across domains, until ``count`` documents.

    Sampling whole prompts keeps the three keys of a prompt together, which
    preserves the document-level clustering the intervals assume.
    """
    if count <= 0 or len(documents) <= count:
        return documents
    by_domain: dict[str, list[Document]] = {}
    for document in documents:
        by_domain.setdefault(document.domain, []).append(document)
    prompts_needed = max(1, count // max(1, keys_per_prompt))
    per_domain = max(1, prompts_needed // max(1, len(by_domain)))
    chosen: list[Document] = []
    for domain in sorted(by_domain):
        seen: list[str] = []
        for document in by_domain[domain]:
            if document.prompt_id not in seen:
                if len(seen) >= per_domain:
                    continue
                seen.append(document.prompt_id)
            if document.prompt_id in seen:
                chosen.append(document)
    return chosen[:count]


def load_measurements(path: str | Path) -> dict[Strategy, Measurement]:
    table: dict[Strategy, Measurement] = {}
    target = Path(path)
    if not target.exists():
        return table
    with target.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            steps: Strategy = tuple(
                (step["tactic"], float(step["intensity"])) for step in row["strategy"]
            )
            key = strategy_key(steps)
            table[key] = Measurement(
                strategy=key,
                removal=float(row["removal"]),
                preservation=float(row["preservation"]),
                n_documents=int(row.get("n_documents", 0)),
                n_prompts=int(row.get("n_prompts", 0)),
            )
    return table


class CorpusScorer:
    """Callable measurement source for `SearchEngine`."""

    def __init__(
        self,
        documents: Sequence[Document],
        *,
        executor: ChainExecutor,
        detector: Any,
        bert: Any,
        comet: Any,
        output: str | Path,
        alpha: float = 0.05,
        workers: int = 1,
        metrics_batch: int = 16,
        seed: int = 0,
        price_in_per_mtok: float = 0.0,
        price_out_per_mtok: float = 0.0,
        calls_per_tactic: dict[str, int] | None = None,
        max_new_measurements: int | None = None,
        max_cost_usd: float | None = None,
        document_output: str | Path | None = None,
        log: Callable[[str], None] = print,
    ) -> None:
        if not documents:
            raise ValueError("no documents to measure")
        self.documents = list(documents)
        self.executor = executor
        self.detector = detector
        self.bert = bert
        self.comet = comet
        self.output = Path(output)
        self.output.parent.mkdir(parents=True, exist_ok=True)
        self.alpha = alpha
        self.workers = max(1, workers)
        self.metrics_batch = max(1, metrics_batch)
        self.seed = seed
        self.price_in = price_in_per_mtok
        self.price_out = price_out_per_mtok
        self.calls_per_tactic = calls_per_tactic or {}
        self.max_new_measurements = max_new_measurements
        self.max_cost_usd = max_cost_usd
        self.document_output = Path(document_output) if document_output else None
        if self.document_output is not None:
            self.document_output.parent.mkdir(parents=True, exist_ok=True)
        self.log = log
        self.document_set_sha256 = hashlib.sha256(
            "\n".join(sorted(document.doc_id for document in self.documents)).encode()
        ).hexdigest()
        self._rows = load_measurements(self.output)
        self._new = 0
        self._spent = self._existing_spend()
        self._write_lock = threading.Lock()

    def _existing_spend(self) -> float:
        if not self.output.exists():
            return 0.0
        spent = 0.0
        with self.output.open("r", encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if line:
                    spent += float(json.loads(line).get("estimated_cost_usd", 0.0))
        return spent

    def __len__(self) -> int:
        return len(self._rows)

    @property
    def spent_usd(self) -> float:
        return self._spent

    def _estimate_cost(
        self, texts: Sequence[str], sources: Sequence[str], strategy: Strategy
    ) -> float:
        calls = sum(self.calls_per_tactic.get(tactic, 1) for tactic, _ in strategy)
        source_tokens = sum(len(text) for text in sources) / 4.0
        output_tokens = sum(len(text) for text in texts) / 4.0
        return calls * (
            source_tokens / 1e6 * self.price_in + output_tokens / 1e6 * self.price_out
        )

    def _apply(self, strategy: Strategy) -> list[str | None]:
        def one(document: Document) -> str | None:
            try:
                return self.executor.run(
                    document.text, strategy, doc_id=document.doc_id
                ).text
            except PaymentRequiredError:
                raise
            except Exception as error:  # noqa: BLE001 - one document must not stop a run
                self.log(f"attack failed for {document.doc_id}: {error}")
                return None

        with ThreadPoolExecutor(max_workers=self.workers) as pool:
            return list(pool.map(one, self.documents))

    def _measure(self, strategy: Strategy) -> Measurement:
        sources = [document.text for document in self.documents]
        texts = self._apply(strategy)
        usable = [index for index, text in enumerate(texts) if text and text.strip()]
        pairs = [(sources[index], str(texts[index])) for index in usable]

        bert_scores = batched_scores(self.bert, pairs, self.metrics_batch)
        comet_scores = batched_scores(self.comet, pairs, self.metrics_batch)
        preservation = [0.0] * len(texts)
        for index, bert_value, comet_value in zip(
            usable, bert_scores, comet_scores, strict=True
        ):
            preservation[index] = composite(
                {"bertscore": bert_value, "comet": min(1.0, max(0.0, comet_value))}
            )
        removed: list[bool] = []
        pvalues: list[float | None] = []
        detector_scores: list[float | None] = []
        failed = len(texts) - len(usable)
        usable_set = set(usable)
        for index, (document, text) in enumerate(zip(self.documents, texts, strict=True)):
            if index not in usable_set:
                removed.append(False)
                pvalues.append(None)
                detector_scores.append(None)
                continue
            try:
                score = self.detector.score(text, document.key)
                is_removed = score_is_removed(score, alpha=self.alpha)
            except Exception as error:  # noqa: BLE001 - a degenerate text is a failed document
                self.log(f"detection failed for {document.doc_id}: {error}")
                failed += 1
                removed.append(False)
                pvalues.append(None)
                detector_scores.append(None)
                continue
            removed.append(is_removed)
            pvalues.append(
                None
                if getattr(score, "pvalue", None) is None
                else float(score.pvalue)
            )
            detector_scores.append(
                float(score.score) if getattr(score, "score", None) is not None else None
            )
        cost = self._estimate_cost([text or "" for text in texts], sources, strategy)
        measurement = Measurement(
            strategy=strategy,
            removal=sum(removed) / len(removed),
            preservation=sum(preservation) / len(preservation),
            n_documents=len(removed),
            n_prompts=len({document.prompt_id for document in self.documents}),
        )
        row = {
            "strategy": [
                {"tactic": tactic, "intensity": level} for tactic, level in strategy
            ],
            "removal": measurement.removal,
            "preservation": measurement.preservation,
            "n_documents": measurement.n_documents,
            "n_prompts": measurement.n_prompts,
            "failed_documents": failed,
            "document_set_sha256": self.document_set_sha256,
            "estimated_cost_usd": cost,
        }
        with self._write_lock:
            with self.output.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(row, ensure_ascii=False) + "\n")
            self._rows[strategy_key(strategy)] = measurement
            self._new += 1
            self._spent += cost
        if self.document_output is not None:
            self._write_documents(
                strategy,
                texts,
                usable_set,
                preservation,
                removed,
                pvalues,
                detector_scores,
                bert_scores,
                comet_scores,
            )
        return measurement

    def _write_documents(
        self,
        strategy: Strategy,
        texts: Sequence[str | None],
        usable: set[int],
        preservation: Sequence[float],
        removed: Sequence[bool],
        pvalues: Sequence[float | None],
        detector_scores: Sequence[float | None],
        bert_scores: Sequence[float],
        comet_scores: Sequence[float],
    ) -> None:
        """Append one row per document, so slices can be rebuilt without a rerun."""
        target = self.document_output
        if target is None:
            return
        bert_by_index = dict(zip(usable, bert_scores, strict=True))
        comet_by_index = dict(zip(usable, comet_scores, strict=True))
        slug = strategy_slug(strategy)
        with self._write_lock:
            with target.open("a", encoding="utf-8") as handle:
                for index, document in enumerate(self.documents):
                    ok = index in usable
                    attacked = texts[index]
                    handle.write(
                        json.dumps(
                            {
                                "strategy": slug,
                                "doc_id": document.doc_id,
                                "prompt_id": document.prompt_id,
                                "domain": document.domain,
                                "key": document.key,
                                "tokens": document.tokens,
                                "removed": bool(removed[index]),
                                "pvalue": pvalues[index],
                                "detector_score": detector_scores[index],
                                "bertscore": bert_by_index.get(index),
                                "comet": comet_by_index.get(index),
                                "S": preservation[index] if ok else None,
                                "length_ratio": (
                                    length_ratio(document.text, attacked)
                                    if ok and attacked
                                    else None
                                ),
                                "edit_rate": (
                                    edit_rate(document.text, attacked) if ok and attacked else None
                                ),
                            },
                            ensure_ascii=False,
                        )
                        + "\n"
                    )

    def __call__(self, strategy: Strategy) -> Measurement:
        cached = self._rows.get(strategy_key(strategy))
        if cached is not None:
            return cached
        if self.max_cost_usd is not None and self._spent >= self.max_cost_usd:
            raise SearchBudgetExceeded(
                f"spent ${self._spent:.2f} of ${self.max_cost_usd:.2f} before "
                f"{strategy_slug(strategy)}"
            )
        if (
            self.max_new_measurements is not None
            and self._new >= self.max_new_measurements
        ):
            raise SearchBudgetExceeded(
                f"measured {self._new} new strategies, the limit for this run"
            )
        measurement = self._measure(strategy)
        self.log(
            f"measured {strategy_slug(strategy)}: removal {measurement.removal:.3f}, "
            f"S {measurement.preservation:.3f} on {measurement.n_documents} docs "
            f"(new {self._new}, spent ${self._spent:.2f})"
        )
        return measurement
