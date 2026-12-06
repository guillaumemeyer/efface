#!/usr/bin/env python3
"""Re-score the subset shortlist on the full search split (W3.6 check).

Reads the shortlist from a `search-summary-<row>-sub240.json`, measures each
chain on the full search split, and reports the difference between the subset
and full-split removal and preservation. Output goes to its own file so the
subset measurements are never mixed with full-split ones.

Usage:
    python scripts/measure_shortlist.py --row g1
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from efface.attacks import build, needs_model
from efface.attacks.client import OpenAICompatibleChat
from efface.attacks.mlm import RobertaFiller
from efface.chains import ChainExecutor, DiskCache
from efface.config import attacker_manifest, load, search_attacker
from efface.detect import MarkLLMDetector, NullModel
from efface.evaluate.preservation import BertScore, Comet
from efface.search.runner import CorpusScorer, Document
from efface.search.strategy import parse_slug, strategy_key, strategy_slug
from efface.watermark import MarkLLMBackend, read_jsonl

CALLS_PER_TACTIC = {
    "instruction_paraphrase": 1,
    "discourse_paraphrase": 1,
    "document_rewrite": 1,
    "regeneration": 1,
    "backtranslate_single": 2,
    "backtranslate_multi": 2,
    "crosslingual_generation": 3,
    "synonym_substitution": 1,
}


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--row", required=True)
    parser.add_argument("--config", default="configs/generators.yaml")
    parser.add_argument("--corpus", default=None)
    parser.add_argument("--prompts", default="data/prompts/all.jsonl")
    parser.add_argument("--summary", default=None)
    parser.add_argument("--subset-measurements", default=None)
    parser.add_argument("--output", default=None)
    parser.add_argument("--report", default=None)
    parser.add_argument("--null", default=None)
    parser.add_argument("--markllm-dir", default="~/MarkLLM")
    parser.add_argument("--workers", type=int, default=32)
    parser.add_argument("--metrics-batch", type=int, default=32)
    parser.add_argument("--metric-device", default="mps")
    parser.add_argument("--comet-gpus", type=int, default=1)
    parser.add_argument(
        "--split", default="search", choices=["search", "holdout"],
        help="prompt split to score the shortlist on",
    )
    parser.add_argument(
        "--mlm-device", default="cpu", choices=["cpu", "cuda"],
        help="device for the roberta-large masked-LM filler",
    )
    parser.add_argument("--min-tokens", type=int, default=150)
    parser.add_argument("--attacker", default=search_attacker())
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--cache-dir", default=None)
    parser.add_argument(
        "--document-output",
        default=None,
        help="optional JSONL path for one row per document (domain, length, S, removal)",
    )
    parser.add_argument(
        "--control",
        action="store_true",
        help="also measure the unicode_scrub control row",
    )
    parser.add_argument(
        "--control-only",
        action="store_true",
        help="measure only the unicode_scrub control row",
    )
    return parser.parse_args(argv)


def main() -> int:
    args = parse_args()
    row = load(args.config)["rows"][args.row]
    corpus = args.corpus or f"results/corpus-{args.row}-full.jsonl"
    summary_path = Path(args.summary or f"results/search-summary-{args.row}.json")
    subset_path = Path(
        args.subset_measurements or f"results/measurements-{args.row}.jsonl"
    )
    output = Path(
        args.output or f"results/shortlist-{args.split}-{args.row}.jsonl"
    )
    report_path = Path(
        args.report or f"results/shortlist-{args.split}-delta-{args.row}.json"
    )

    summary = json.loads(summary_path.read_text())
    strategies = [parse_slug(entry["strategy"]) for entry in summary["shortlist"]]
    if args.control_only:
        strategies = [(("unicode_scrub", 1.0),)]
    elif args.control:
        strategies.insert(0, (("unicode_scrub", 1.0),))
    if not strategies:
        raise SystemExit("the summary has no shortlist")

    splits = {
        str(prompt["prompt_id"]): str(prompt.get("split", ""))
        for prompt in read_jsonl(args.prompts)
    }
    backend = MarkLLMBackend(
        markllm_dir=args.markllm_dir,
        model=row["model"],
        revision=row.get("revision"),
        key_seed=int(row.get("key_seed", 20261117)),
    )
    documents = []
    for record in read_jsonl(corpus):
        if splits.get(str(record["prompt_id"]), "") != args.split:
            continue
        tokenizer = backend.scheme_for(int(record["key"])).config.generation_tokenizer
        tokens = len(tokenizer(record["text"], add_special_tokens=False)["input_ids"])
        if tokens < args.min_tokens:
            continue
        documents.append(
            Document(
                doc_id=str(record["doc_id"]),
                prompt_id=str(record["prompt_id"]),
                domain=str(record.get("domain", "")),
                key=int(record["key"]),
                text=str(record["text"]),
                tokens=tokens,
            )
        )
    print(f"{args.split} split: {len(documents)} documents")

    null = NullModel.analytic()
    null_path = Path(args.null or f"results/detection/null-{args.row}.json")
    if null_path.exists():
        null = NullModel.from_dict(json.loads(null_path.read_text())["null"])
    detector = MarkLLMDetector(backend, null=null)

    attacker = load("configs/attackers.yaml")["attackers"][args.attacker]
    provider = attacker["provider"]
    chat = OpenAICompatibleChat.from_env(
        base_url_env=provider["base_url_env"],
        api_key_env=provider["api_key_env"],
        model=attacker["model"],
        temperature=float(attacker.get("temperature", 0.9)),
        timeout=float(attacker.get("timeout", 120.0)),
        max_tokens=attacker.get("max_tokens"),
        reasoning_effort=attacker.get("reasoning_effort"),
        extra_body=attacker.get("extra_body"),
    )
    tactic_settings = load("configs/tactics.yaml").get("tactics", {})
    filler = RobertaFiller(device=args.mlm_device)

    def make_attack(name: str):
        return build(
            name,
            chat=chat if needs_model(name) else None,
            filler=filler if name == "mlm_infill" else None,
            settings=tactic_settings.get(name, {}),
        )

    executor = ChainExecutor(
        make_attack,
        cache=DiskCache(args.cache_dir or f"results/cache-{args.row}-{args.attacker}"),
        seed=args.seed,
        namespace=f"{attacker['model']}@{attacker.get('snapshot', 'unpinned')}",
    )
    pricing = attacker["pricing_usd_per_mtok"]
    scorer = CorpusScorer(
        documents,
        executor=executor,
        detector=detector,
        bert=BertScore(device=args.metric_device),
        comet=Comet(
            device=args.metric_device,
            batch_size=args.metrics_batch,
            gpus=args.comet_gpus,
        ),
        output=output,
        workers=args.workers,
        metrics_batch=args.metrics_batch,
        seed=args.seed,
        price_in_per_mtok=float(pricing["input"]),
        price_out_per_mtok=float(pricing["output"]),
        calls_per_tactic=CALLS_PER_TACTIC,
        document_output=args.document_output,
    )

    subset = {}
    if subset_path.exists():
        for line in subset_path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                entry = json.loads(line)
                steps = tuple(
                    (step["tactic"], float(step["intensity"]))
                    for step in entry["strategy"]
                )
                subset[strategy_key(steps)] = entry

    rows = []
    for strategy in strategies:
        measurement = scorer(strategy)
        previous = subset.get(strategy_key(strategy))
        rows.append(
            {
                "strategy": strategy_slug(strategy),
                "full_removal": measurement.removal,
                "full_preservation": measurement.preservation,
                "subset_removal": previous["removal"] if previous else None,
                "subset_preservation": previous["preservation"] if previous else None,
                "removal_delta": (
                    measurement.removal - previous["removal"] if previous else None
                ),
                "preservation_delta": (
                    measurement.preservation - previous["preservation"]
                    if previous
                    else None
                ),
                "n_documents": measurement.n_documents,
            }
        )
    report = {
        "row": args.row,
        "split": args.split,
        "attacker": attacker_manifest(args.attacker, attacker),
        "n_documents": len(documents),
        "chains": rows,
    }
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    header = (
        f"{'chain':60s} {'full R':>7s} {'sub R':>7s} {'ΔR':>7s} "
        f"{'full S':>7s} {'sub S':>7s} {'ΔS':>7s}"
    )
    print(header)
    for entry in rows:
        sub_r = entry["subset_removal"]
        sub_s = entry["subset_preservation"]
        delta_r = entry["removal_delta"]
        delta_s = entry["preservation_delta"]
        print(
            f"{entry['strategy'][:60]:60s} {entry['full_removal']:7.3f} "
            f"{(sub_r if sub_r is not None else float('nan')):7.3f} "
            f"{(delta_r if delta_r is not None else float('nan')):7.3f} "
            f"{entry['full_preservation']:7.3f} "
            f"{(sub_s if sub_s is not None else float('nan')):7.3f} "
            f"{(delta_s if delta_s is not None else float('nan')):7.3f}"
        )
    print(f"wrote {report_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
