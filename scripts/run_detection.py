#!/usr/bin/env python3
"""W2.13: unattacked detection curve per generator row.

Generates watermarked documents (one per prompt per key), generates an
unwatermarked calibration set, fits the null from D10, scores the watermarked
documents under their generating key, and writes the gate report that G2b
reads. Every step is resumable: an existing corpus or null is reused.

The gate is preregistered: observed TPR at alpha = 0.05 of at least 0.80 and a
Wilson lower bound of at least 0.70 on at least 200 documents per row.

Usage:
    python scripts/run_detection.py --row g1 --per-domain 25
"""

from __future__ import annotations

import argparse
import json
import statistics
from pathlib import Path
from typing import Any

from efface.config import load
from efface.detect import MarkLLMDetector, NullModel
from efface.evaluate import is_removed
from efface.evaluate.stats import (
    detection_check_pass,
    tpr_at_fpr_parametric,
    wilson_interval,
)
from efface.watermark import (
    MarkLLMBackend,
    WatermarkGenerator,
    generate_corpus,
    read_jsonl,
    write_jsonl,
)
from efface.watermark.base import GenerationRequest


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/generators.yaml")
    parser.add_argument("--prompts", default="data/prompts/all.jsonl")
    parser.add_argument("--row", required=True)
    parser.add_argument("--per-domain", type=int, default=25)
    parser.add_argument("--calibration", type=int, default=220)
    parser.add_argument("--markllm-dir", default="~/MarkLLM")
    parser.add_argument("--out-dir", default="results/detection")
    parser.add_argument("--min-tokens", type=int, default=150)
    parser.add_argument("--alpha", type=float, default=0.05)
    parser.add_argument("--force", action="store_true")
    parser.add_argument(
        "--batch-size",
        type=int,
        default=None,
        help="documents per forward pass; default from the generator row",
    )
    return parser.parse_args()


def select_prompts(path: str, *, split: str, per_domain: int) -> list[dict[str, Any]]:
    prompts = [prompt for prompt in read_jsonl(path) if prompt.get("split") == split]
    chosen: dict[str, int] = {}
    selected = []
    for prompt in prompts:
        domain = prompt["domain"]
        if chosen.get(domain, 0) >= per_domain:
            continue
        chosen[domain] = chosen.get(domain, 0) + 1
        selected.append(prompt)
    return selected


def token_count(backend: MarkLLMBackend, text: str, key: int) -> int:
    tokenizer = backend.scheme_for(key).config.generation_tokenizer
    return len(tokenizer(text, add_special_tokens=False)["input_ids"])


def ensure_watermarked(
    *,
    row: dict[str, Any],
    prompts: list[dict[str, Any]],
    backend: MarkLLMBackend,
    config_path: str,
    output: Path,
    force: bool,
    batch_size: int,
) -> list[dict[str, Any]]:
    expected = len(prompts) * len(row["keys"])
    if output.exists() and not force:
        records = list(read_jsonl(output))
        if len(records) >= expected:
            print(f"watermarked corpus exists: {len(records)} records")
            return records
    records = list(
        generate_corpus(
            prompts=prompts,
            row=row,
            generator=WatermarkGenerator(backend),
            config_path=config_path,
            markllm_dir=backend.markllm_dir,
            model_revision=row.get("revision"),
            seed=0,
            batch_size=batch_size,
        )
    )
    write_jsonl(records, output)
    print(f"watermarked corpus: wrote {len(records)} records to {output}")
    return records


def ensure_calibration(
    *,
    row: dict[str, Any],
    prompts: list[dict[str, Any]],
    backend: MarkLLMBackend,
    target: int,
    output: Path,
    force: bool,
) -> list[dict[str, Any]]:
    """Unwatermarked documents, cycling prompts then seeds, until ``target``."""
    records = list(read_jsonl(output)) if output.exists() and not force else []
    if len(records) >= target:
        print(f"calibration corpus exists: {len(records)} records")
        return records
    # Resume: the sequence is deterministic, so existing ids are skipped and
    # only the missing tail is generated.
    by_id = {record["doc_id"]: record for record in records}
    seed = 0
    while len(records) < target:
        for prompt in prompts:
            if len(records) >= target:
                break
            key = int(row["keys"][len(by_id) % len(row["keys"])])
            doc_id = f"null-{prompt['prompt_id']}-s{seed}-k{key}"
            if doc_id in by_id:
                continue
            request = GenerationRequest(
                doc_id=doc_id,
                prompt=prompt["prompt"],
                key=key,
                model=row["model"],
                scheme=row["scheme"],
                max_new_tokens=int(row.get("max_new_tokens", 400)),
                min_new_tokens=int(row.get("min_new_tokens", 0)),
                temperature=float(row.get("temperature", 0.7)),
                top_p=float(row.get("top_p", 0.9)),
                seed=seed,
                domain=str(prompt.get("domain", "")),
            )
            text = backend.generate_unwatermarked(
                request.prompt, key=key, seed=seed, request=request
            )
            by_id[doc_id] = True
            records.append(
                {
                    "doc_id": request.doc_id,
                    "prompt_id": prompt["prompt_id"],
                    "domain": request.domain,
                    "key": key,
                    "seed": seed,
                    "text": text,
                }
            )
        seed += 1
    write_jsonl(records, output)
    print(f"calibration corpus: wrote {len(records)} records to {output}")
    return records


def fit_null(
    *,
    calibration: list[dict[str, Any]],
    detector: MarkLLMDetector,
    output: Path,
    force: bool,
) -> tuple[NullModel, list[dict[str, Any]]]:
    if output.exists() and not force:
        data = json.loads(output.read_text(encoding="utf-8"))
        return NullModel.from_dict(data["null"]), data["documents"]
    documents = []
    samples = []
    skipped = 0
    for record in calibration:
        key = int(record["key"])
        if token_count(detector.backend, record["text"], key) < 10:
            # MarkLLM's g-value computation needs at least ngram_len tokens.
            skipped += 1
            continue
        score = detector.score(record["text"], key)
        samples.append((score.score, score.n_eff))
        documents.append(
            {
                "doc_id": record["doc_id"],
                "key": record["key"],
                "score": score.score,
                "n_eff": score.n_eff,
            }
        )
    null = NullModel.fit(samples)
    scores = [score for score, _ in samples]
    analytic = NullModel.analytic()
    analytic_below = sum(
        1 for score, n_eff in samples if analytic.pvalue(score, n_eff) < 0.05
    ) / len(samples)
    payload = {
        "null": null.to_dict(),
        "documents": documents,
        "diagnostics": {
            "documents": len(samples),
            "mean_score": statistics.mean(scores),
            "sd_score": statistics.pstdev(scores),
            "analytic_fraction_below_0.05": analytic_below,
            "skipped_short": skipped,
            "n_eff_min": min(n_eff for _, n_eff in samples),
            "n_eff_max": max(n_eff for _, n_eff in samples),
        },
    }
    output.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"null: fitted on {len(samples)} documents")
    return null, documents


def main() -> int:
    args = parse_args()
    config = load(args.config)
    row = config["rows"][args.row]
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    backend = MarkLLMBackend(
        markllm_dir=args.markllm_dir,
        model=row["model"],
        revision=row.get("revision"),
        key_seed=int(row.get("key_seed", 20261117)),
    )

    watermarked_prompts = select_prompts(
        args.prompts, split="search", per_domain=args.per_domain
    )
    calibration_prompts = select_prompts(
        args.prompts, split="holdout", per_domain=args.per_domain + 15
    )
    print(
        f"{args.row}: {len(watermarked_prompts)} watermarked prompts, "
        f"{len(calibration_prompts)} calibration prompts"
    )

    corpus = ensure_watermarked(
        row=row,
        prompts=watermarked_prompts,
        backend=backend,
        config_path=args.config,
        output=out_dir / f"corpus-{args.row}.jsonl",
        force=args.force,
        batch_size=int(args.batch_size or row.get("batch_size", 1)),
    )
    calibration = ensure_calibration(
        row=row,
        prompts=calibration_prompts,
        backend=backend,
        target=args.calibration,
        output=out_dir / f"calibration-{args.row}.jsonl",
        force=args.force,
    )

    detector = MarkLLMDetector(backend)
    null, calibration_scores = fit_null(
        calibration=calibration,
        detector=detector,
        output=out_dir / f"null-{args.row}.json",
        force=args.force,
    )
    detector = MarkLLMDetector(backend, null=null)

    scores_path = out_dir / f"scores-{args.row}.jsonl"
    if scores_path.exists() and not args.force:
        scored = list(read_jsonl(scores_path))
        print(f"scores exist: {len(scored)} records")
    else:
        scored = []
        for record in corpus:
            text = record["text"]
            key = int(record["key"])
            if token_count(backend, text, key) < args.min_tokens:
                continue
            score = detector.score(text, key)
            scored.append(
                {
                    "doc_id": record["doc_id"],
                    "prompt_id": record["prompt_id"],
                    "domain": record["domain"],
                    "key": key,
                    "model": record["model"],
                    "score": score.score,
                    "n_eff": score.n_eff,
                    "pvalue": score.pvalue,
                    "detected": not is_removed(score.pvalue, alpha=args.alpha),
                    "tokens": token_count(backend, text, key),
                }
            )
        write_jsonl(scored, scores_path)
        print(f"scores: wrote {len(scored)} records to {scores_path}")

    detected = [bool(record["detected"]) for record in scored]
    successes = sum(detected)
    low, high = wilson_interval(successes, len(detected)) if detected else (0.0, 0.0)
    tpr = successes / len(detected) if detected else 0.0
    positives = [float(record["score"]) for record in scored]
    negatives = [float(record["score"]) for record in calibration_scores]
    tpr_1pct = tpr_at_fpr_parametric(positives, negatives, fpr=0.01)
    # Empirical 1% quantile of the calibration set, reported as a diagnostic.
    ordered = sorted(negatives, reverse=True)
    index = max(0, int(round(0.01 * len(ordered))) - 1)
    empirical_threshold = ordered[index] if ordered else 0.0
    empirical_tpr = (
        sum(1 for score in positives if score >= empirical_threshold) / len(positives)
        if positives
        else 0.0
    )
    passes = bool(
        detected
        and detection_check_pass(
            detected, observed_floor=0.80, lower_bound_floor=0.70
        )
        and len(detected) >= 200
        and len(negatives) >= 200
    )
    report = {
        "row": args.row,
        "model": row["model"],
        "scheme": row["scheme"],
        "generated_documents": len(corpus),
        "scored_documents": len(scored),
        "discarded_short": len(corpus) - len(scored),
        "min_tokens": args.min_tokens,
        "alpha": args.alpha,
        "detected": successes,
        "tpr_at_alpha": tpr,
        "wilson_lower": low,
        "wilson_upper": high,
        "calibration_documents": len(negatives),
        "tpr_at_1pct_fpr_parametric": tpr_1pct,
        "empirical_calibration_quantile": empirical_threshold,
        "empirical_tpr_at_1pct": empirical_tpr,
        "null": null.to_dict(),
        "gate": {
            "passes": passes,
            "observed_floor": 0.80,
            "lower_bound_floor": 0.70,
            "min_documents": 200,
        },
        "domains": {
            domain: sum(1 for record in scored if record["domain"] == domain)
            for domain in sorted({record["domain"] for record in scored})
        },
    }
    (out_dir / f"report-{args.row}.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    verdict = "PASS" if passes else "FAIL"
    print(
        f"{args.row}: G2b {verdict}. TPR {tpr:.3f} "
        f"(Wilson {low:.3f}-{high:.3f}) on {len(scored)} documents; "
        f"TPR@1%FPR {tpr_1pct:.3f}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
