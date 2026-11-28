#!/usr/bin/env python3
"""W2.11: pilot on 20 documents and three tactics, end to end.

Measures what G2 needs: wall time per attack, API tokens and cost per document,
removal under the fitted null, and the preservation composite with its reported
columns. Writes per-document JSONL and `results/pilot/report.md`.

The attacker is set in `configs/attackers.yaml`. Only the tactics named on the
command line are applied, so a pilot run stays short.

Usage:
    QWEN_BASE_URL=http://localhost:8000/v1 QWEN_API_KEY=local python scripts/run_pilot.py \
      --corpus results/detection/corpus-g1.jsonl --documents 20
"""

from __future__ import annotations

import argparse
import json
import statistics
import time
from pathlib import Path
from typing import Any

from efface.attacks import build, needs_model
from efface.attacks.client import OpenAICompatibleChat
from efface.attacks.mlm import RobertaFiller
from efface.config import load, search_attacker
from efface.evaluate import is_removed
from efface.evaluate.preservation import BertScore, Comet, composite, length_ratio
from efface.watermark import read_jsonl, write_jsonl

# Calls to the attacker per document, used for the cost projection. The pilot
# measures them directly; this table only labels the expectation.
EXPECTED_CALLS = {
    "instruction_paraphrase": 1,
    "discourse_paraphrase": 1,
    "document_rewrite": 1,
    "regeneration": 1,
    "backtranslate_single": 2,
    "backtranslate_multi": 2,
    "crosslingual_generation": 3,
    "synonym_substitution": 1,
}

NODE_APPLICATIONS = 315_000  # docs/budget.md, both rows and both splits


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--corpus", default="results/detection/corpus-g1.jsonl")
    parser.add_argument("--row", default="g1")
    parser.add_argument("--documents", type=int, default=20)
    parser.add_argument(
        "--tactics",
        default="instruction_paraphrase,backtranslate_single,typo_noise",
    )
    parser.add_argument("--attacker", default=search_attacker())
    parser.add_argument("--null", default="results/detection/null-g1.json")
    parser.add_argument("--out-dir", default="results/pilot")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--no-detect", action="store_true")
    parser.add_argument("--config", default="configs/generators.yaml")
    return parser.parse_args()


def balanced_documents(corpus: list[dict[str, Any]], count: int) -> list[dict[str, Any]]:
    usable = [record for record in corpus if len(record["text"].split()) >= 120]
    by_domain: dict[str, list[dict[str, Any]]] = {}
    for record in usable:
        by_domain.setdefault(record["domain"], []).append(record)
    domains = sorted(by_domain)
    per_domain = max(1, count // len(domains))
    chosen = []
    for domain in domains:
        seen_prompts: set[str] = set()
        for record in by_domain[domain]:
            if len(seen_prompts) >= per_domain:
                break
            if record["prompt_id"] in seen_prompts:
                continue
            seen_prompts.add(record["prompt_id"])
            chosen.append(record)
    remainder = count - len(chosen)
    if remainder > 0:
        taken = {record["doc_id"] for record in chosen}
        for record in usable:
            if remainder == 0:
                break
            if record["doc_id"] not in taken:
                chosen.append(record)
                remainder -= 1
    return chosen[:count]


def build_chat(attacker: str) -> OpenAICompatibleChat:
    config = load("configs/attackers.yaml")["attackers"][attacker]
    provider = config["provider"]
    return OpenAICompatibleChat.from_env(
        base_url_env=provider["base_url_env"],
        api_key_env=provider["api_key_env"],
        model=config["model"],
        temperature=float(config.get("temperature", 0.9)),
        reasoning_effort=config.get("reasoning_effort"),
        extra_body=config.get("extra_body"),
    )


def scorer_for(tactic: str, *, chat: OpenAICompatibleChat, settings: dict[str, Any]):
    filler = RobertaFiller() if tactic == "mlm_infill" else None
    return build(
        tactic,
        chat=chat if needs_model(tactic) else None,
        filler=filler,
        settings=settings,
    )


def load_detector(row: dict[str, Any], null_path: str, markllm_dir: str):
    from efface.detect import MarkLLMDetector, NullModel
    from efface.watermark import MarkLLMBackend

    backend = MarkLLMBackend(
        markllm_dir=markllm_dir,
        model=row["model"],
        revision=row.get("revision"),
        key_seed=int(row.get("key_seed", 20261117)),
    )
    null = NullModel.analytic()
    path = Path(null_path)
    if path.exists():
        data = json.loads(path.read_text(encoding="utf-8"))
        null = NullModel.from_dict(data["null"])
    return MarkLLMDetector(backend, null=null)


def main() -> int:
    args = parse_args()
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    corpus = list(read_jsonl(args.corpus))
    documents = balanced_documents(corpus, args.documents)
    if not documents:
        raise SystemExit(f"no documents in {args.corpus}")

    tactic_config = load("configs/tactics.yaml")
    attacker_config = load("configs/attackers.yaml")["attackers"][args.attacker]
    pricing = attacker_config["pricing_usd_per_mtok"]
    tactics_requested = [
        name.strip() for name in args.tactics.split(",") if name.strip()
    ]
    needs_chat = any(needs_model(name) for name in tactics_requested)
    chat = build_chat(args.attacker) if needs_chat else None
    row = load(args.config)["rows"][args.row]
    detector = None if args.no_detect else load_detector(row, args.null, "~/MarkLLM")

    tactics = tactics_requested
    attacked: list[dict[str, Any]] = []
    for tactic in tactics:
        settings = tactic_config.get("tactics", {}).get(tactic, {})
        instance = scorer_for(tactic, chat=chat, settings=settings)
        intensity = float(settings.get("default", getattr(instance, "default_intensity", 1.0)))
        for record in documents:
            started = time.perf_counter()
            text = instance.apply(record["text"], intensity=intensity, seed=args.seed)
            seconds = time.perf_counter() - started
            row_record = {
                "doc_id": record["doc_id"],
                "prompt_id": record["prompt_id"],
                "domain": record["domain"],
                "key": record["key"],
                "tactic": tactic,
                "intensity": intensity,
                "seed": args.seed,
                "source_text": record["text"],
                "text": text,
                "seconds": round(seconds, 4),
                "source_chars": len(record["text"]),
                "text_chars": len(text),
                "expected_calls": EXPECTED_CALLS.get(tactic, 1),
            }
            if detector is not None:
                score = detector.score(text, int(record["key"]))
                row_record.update(
                    {
                        "detector_score": score.score,
                        "pvalue": score.pvalue,
                        "n_eff": score.n_eff,
                        "removed": is_removed(score.pvalue),
                    }
                )
            attacked.append(row_record)
        print(f"{tactic}: {len(documents)} documents")
    write_jsonl(attacked, out_dir / "attacked.jsonl")

    # Preservation is scored per tactic in one batch each.
    metrics: list[dict[str, Any]] = []
    bert = BertScore(device="cpu")
    comet = Comet(device="cpu")
    for tactic in tactics:
        rows = [record for record in attacked if record["tactic"] == tactic]
        pairs = [(record["source_text"], record["text"]) for record in rows]
        started = time.perf_counter()
        bert_scores = bert.score(pairs)
        comet_scores = comet.score(pairs)
        metric_seconds = time.perf_counter() - started
        for record, bert_value, comet_value in zip(rows, bert_scores, comet_scores, strict=True):
            values = {"bertscore": bert_value, "comet": min(1.0, max(0.0, comet_value))}
            metrics.append(
                {
                    "doc_id": record["doc_id"],
                    "tactic": tactic,
                    "bertscore": values["bertscore"],
                    "comet": values["comet"],
                    "composite": composite(values),
                    "length_ratio": length_ratio(record["source_text"], record["text"]),
                }
            )
        print(f"{tactic}: metrics in {metric_seconds:.1f}s")
    write_jsonl(metrics, out_dir / "metrics.jsonl")

    # Per-tactic summary and the G2 cost projection.
    summary = []
    projected_costs = []
    for tactic in tactics:
        rows = [record for record in attacked if record["tactic"] == tactic]
        tactic_metrics = [row for row in metrics if row["tactic"] == tactic]
        input_tokens = sum(row["source_chars"] for row in rows) / 4.0
        output_tokens = sum(row["text_chars"] for row in rows) / 4.0
        calls = EXPECTED_CALLS.get(tactic, 1) if needs_model(tactic) else 0
        cost = calls * (
            input_tokens / 1e6 * float(pricing["input"])
            + output_tokens / 1e6 * float(pricing["output"])
        )
        per_doc_cost = cost / len(rows)
        projected = per_doc_cost * NODE_APPLICATIONS
        projected_costs.append(projected)
        removed = [row["removed"] for row in rows if "removed" in row]
        summary.append(
            {
                "tactic": tactic,
                "documents": len(rows),
                "mean_seconds": statistics.mean(row["seconds"] for row in rows),
                "mean_composite": statistics.mean(row["composite"] for row in tactic_metrics),
                "below_floor_fraction": sum(
                    1 for row in tactic_metrics if row["composite"] < 0.80
                )
                / len(tactic_metrics),
                "mean_length_ratio": statistics.mean(
                    row["length_ratio"] for row in tactic_metrics
                ),
                "removal_rate": (sum(removed) / len(removed)) if removed else None,
                "mean_pvalue": (
                    statistics.mean(row["pvalue"] for row in rows if "pvalue" in row)
                    if removed
                    else None
                ),
                "calls_per_document": calls,
                "estimated_cost_per_document_usd": per_doc_cost,
                "projected_search_cost_usd": projected,
            }
        )

    projected_total = sum(projected_costs)
    budget_cap = float(load("configs/search.yaml")["cost"]["api_cap_usd"])
    model_seconds = [
        entry["mean_seconds"] for entry in summary if entry["calls_per_document"] > 0
    ]
    sequential_hours = (
        statistics.mean(model_seconds) * NODE_APPLICATIONS / 3600.0
        if model_seconds
        else 0.0
    )
    g2 = {
        "projected_api_cost_usd": projected_total,
        "api_cap_usd": budget_cap,
        "budget_upper_estimate_usd": 500.0,
        "passes_cost": projected_total <= budget_cap,
        "sequential_runtime_hours": sequential_hours,
        "note": (
            "Projection multiplies the measured per-document cost by "
            f"{NODE_APPLICATIONS} node applications from docs/budget.md. It is "
            "an upper bound: prefix caching reuses every earlier step."
        ),
    }

    report = {
        "row": args.row,
        "model": row["model"],
        "attacker": args.attacker,
        "documents": len(documents),
        "tactics": tactics,
        "null": (
            args.null if Path(args.null).exists() else "analytic (no fitted null found)"
        ),
        "tactics_summary": summary,
        "g2": g2,
    }
    (out_dir / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    lines = [
        "# Pilot (W2.11)",
        "",
        f"Row {args.row} (`{row['model']}`), attacker `{args.attacker}`. "
        f"{len(documents)} documents, {len(tactics)} tactics.",
        "",
        "| Tactic | Removal | Mean S | Below floor | Length ratio | s/doc | $/doc | Projected $ |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for entry in summary:
        removal = entry["removal_rate"]
        lines.append(
            "| {tactic} | {removal} | {score:.3f} | {below:.2f} | {ratio:.3f} | "
            "{seconds:.2f} | {cost:.4f} | {projected:.0f} |".format(
                tactic=entry["tactic"],
                removal="—" if removal is None else f"{removal:.3f}",
                score=entry["mean_composite"],
                below=entry["below_floor_fraction"],
                ratio=entry["mean_length_ratio"],
                seconds=entry["mean_seconds"],
                cost=entry["estimated_cost_per_document_usd"],
                projected=entry["projected_search_cost_usd"],
            )
        )
    lines += [
        "",
        f"Projected total API cost: **${projected_total:,.0f}** against the "
        f"${budget_cap:,.0f} cap. Cost gate: "
        f"{'pass' if g2['passes_cost'] else 'fail'}.",
        "",
        f"Sequential application at the measured rate would take "
        f"**{sequential_hours:,.0f} hours** over {NODE_APPLICATIONS:,} node "
        "applications. Week 3 needs concurrent attacker calls; the pilot's "
        "timings are per document and single-threaded.",
        "",
        "G2 also requires the measured per-chain wall clock to stay within 2× of "
        "the budget model. Attack seconds above exclude model load and are the "
        "quantity to compare with `docs/budget.md`.",
        "",
        "Detection scores use the fitted null when `--null` resolves; otherwise "
        "the analytic null is used and the row is marked as such.",
    ]
    (out_dir / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
