#!/usr/bin/env python3
"""Run the three-pass search against a generated corpus.

Wires `SearchEngine` to `CorpusScorer`: every strategy the engine asks for is
applied to the search-split documents, detected under the generating key, and
scored with BERTScore and COMET. Measurements append to JSON Lines, so a stopped
run resumes from its cache.

Examples:
    # smoke: 4 documents, at most 2 new measurements
    python scripts/run_search.py --row g1 --limit-docs 4 --stop-after 2

    # full search for one row
    python scripts/run_search.py --row g1 --workers 16
"""

from __future__ import annotations

import argparse
import atexit
import json
import os
import sys
from dataclasses import replace
from pathlib import Path

from efface.attacks import build, needs_model
from efface.attacks.client import OpenAICompatibleChat, PaymentRequiredError
from efface.attacks.mlm import RobertaFiller
from efface.chains import ChainExecutor, DiskCache
from efface.config import attacker_manifest, load, search_attacker
from efface.detect import MarkLLMDetector, NullModel
from efface.evaluate.preservation import BertScore, Comet
from efface.search import SearchEngine, load_settings, write_log
from efface.search.runner import (
    CorpusScorer,
    Document,
    SearchBudgetExceeded,
    limit_by_prompt,
)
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


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/generators.yaml")
    parser.add_argument("--search-config", default="configs/search.yaml")
    parser.add_argument("--tactics-config", default="configs/tactics.yaml")
    parser.add_argument("--attackers-config", default="configs/attackers.yaml")
    parser.add_argument("--row", required=True)
    parser.add_argument("--corpus", default=None)
    parser.add_argument("--prompts", default="data/prompts/all.jsonl")
    parser.add_argument("--split", default="search", choices=["search", "holdout"])
    parser.add_argument("--markllm-dir", default="~/MarkLLM")
    parser.add_argument("--null", default=None)
    parser.add_argument("--measurements", default=None)
    parser.add_argument("--log", default=None)
    parser.add_argument("--summary", default=None)
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--metrics-batch", type=int, default=32)
    parser.add_argument(
        "--mlm-device", default="cpu", choices=["cpu", "cuda"],
        help="device for the roberta-large masked-LM filler",
    )
    parser.add_argument("--metric-device", default="mps")
    parser.add_argument(
        "--comet-gpus",
        type=int,
        default=1,
        help="0 runs COMET on CPU; 1 uses the MPS device on this Mac",
    )
    parser.add_argument("--min-tokens", type=int, default=150)
    parser.add_argument("--limit-docs", type=int, default=0, help="0 uses every document")
    parser.add_argument(
        "--docs-per-strategy",
        type=int,
        default=0,
        help="fixed balanced subset for search decisions; 0 uses every document",
    )
    parser.add_argument(
        "--stop-after", type=int, default=0, help="new measurements before stopping"
    )
    parser.add_argument(
        "--max-depth", type=int, default=None, help="override the configured depth"
    )
    parser.add_argument(
        "--control",
        action="store_true",
        help="measure the unicode_scrub control row before the search",
    )
    parser.add_argument("--max-cost-usd", type=float, default=None)
    parser.add_argument("--attacker", default=search_attacker())
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--cache-dir", default=None)
    return parser.parse_args()


def prompt_splits(path: str) -> dict[str, str]:
    return {
        str(prompt["prompt_id"]): str(prompt.get("split", ""))
        for prompt in read_jsonl(path)
    }


def tokenizer_for(backend: MarkLLMBackend, key: int):
    return backend.scheme_for(key).config.generation_tokenizer


def load_documents(
    path: str,
    *,
    split: str,
    splits: dict[str, str],
    backend: MarkLLMBackend,
    min_tokens: int,
    limit: int,
) -> list[Document]:
    documents: list[Document] = []
    skipped_short = 0
    skipped_split = 0
    for record in read_jsonl(path):
        if splits.get(str(record.get("prompt_id")), "") != split:
            skipped_split += 1
            continue
        tokenizer = tokenizer_for(backend, int(record["key"]))
        tokens = len(tokenizer(record["text"], add_special_tokens=False)["input_ids"])
        if tokens < min_tokens:
            skipped_short += 1
            continue
        documents.append(
            Document(
                doc_id=str(record["doc_id"]),
                prompt_id=str(record["prompt_id"]),
                domain=str(record.get("domain", "")),
                key=int(record["key"]),
                text=str(record["text"]),
            )
        )
        if limit and len(documents) >= limit:
            break
    print(
        f"documents: {len(documents)} (skipped {skipped_split} off-split, "
        f"{skipped_short} below {min_tokens} tokens)"
    )
    return documents


def main() -> int:
    args = parse_args()
    lock = Path(f"results/logs/run_search-{args.row}.lock")
    lock.parent.mkdir(parents=True, exist_ok=True)
    if lock.exists():
        try:
            other = int(lock.read_text(encoding="utf-8").strip())
        except (ValueError, OSError):
            other = None
        if other:
            try:
                os.kill(other, 0)
            except OSError:
                pass
            else:
                print(
                    f"another search for {args.row} is running (pid {other}); exiting",
                    file=sys.stderr,
                )
                return 2
    lock.write_text(str(os.getpid()), encoding="utf-8")
    atexit.register(lambda: lock.unlink(missing_ok=True))
    search_config = load(args.search_config)
    if args.max_cost_usd is None:
        args.max_cost_usd = float(search_config["cost"]["api_cap_usd"])
    row = load(args.config)["rows"][args.row]
    corpus = args.corpus or f"results/corpus-{args.row}-full.jsonl"
    measurements = args.measurements or f"results/measurements-{args.row}.jsonl"
    log_path = args.log or f"results/search-log-{args.row}.jsonl"
    summary_path = args.summary or f"results/search-summary-{args.row}.json"

    backend = MarkLLMBackend(
        markllm_dir=args.markllm_dir,
        model=row["model"],
        revision=row.get("revision"),
        key_seed=int(row.get("key_seed", 20261117)),
    )
    documents = load_documents(
        corpus,
        split=args.split,
        splits=prompt_splits(args.prompts),
        backend=backend,
        min_tokens=args.min_tokens,
        limit=args.limit_docs,
    )
    documents = limit_by_prompt(documents, args.docs_per_strategy)
    if not documents:
        print(f"no usable documents in {corpus}", file=sys.stderr)
        return 2
    print(f"documents for this run: {len(documents)}")

    null = NullModel.analytic()
    null_path = Path(args.null or f"results/detection/null-{args.row}.json")
    if null_path.exists():
        null = NullModel.from_dict(json.loads(null_path.read_text())["null"])
    detector = MarkLLMDetector(backend, null=null)

    attacker = load(args.attackers_config)["attackers"][args.attacker]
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
    tactic_settings = load(args.tactics_config).get("tactics", {})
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
        output=measurements,
        alpha=float(search_config["alpha"]),
        workers=args.workers,
        metrics_batch=args.metrics_batch,
        seed=args.seed,
        price_in_per_mtok=float(pricing["input"]),
        price_out_per_mtok=float(pricing["output"]),
        calls_per_tactic=CALLS_PER_TACTIC,
        max_new_measurements=args.stop_after or None,
        max_cost_usd=args.max_cost_usd,
    )
    print(
        f"search {args.row}: {len(documents)} documents, {len(scorer)} cached "
        f"measurements, {args.workers} workers"
    )

    settings = load_settings(args.search_config, args.tactics_config)
    if args.max_depth is not None:
        settings = replace(settings, max_depth=args.max_depth)
    if args.control:
        control = scorer((("unicode_scrub", 1.0),))
        control_path = Path(f"results/control-{args.row}.json")
        control_path.write_text(
            json.dumps(
                {
                    "row": args.row,
                    "strategy": "unicode_scrub@1",
                    "removal": control.removal,
                    "preservation": control.preservation,
                    "n_documents": control.n_documents,
                    "n_prompts": control.n_prompts,
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        print(
            f"control unicode_scrub: removal {control.removal:.3f}, "
            f"S {control.preservation:.3f}"
        )

    engine = SearchEngine(settings, scorer)
    stop = None
    try:
        result = engine.run()
    except SearchBudgetExceeded as error:
        stop = str(error)
        result = None
        print(f"stopped: {stop}")
    except PaymentRequiredError as error:
        stop = f"payment required: {error}"
        result = None
        print(f"stopped: {stop}")

    write_log(engine.events, log_path)
    summary = engine.summary() if result is None else result.summary()
    summary["stop_reason"] = stop
    summary["estimated_cost_usd"] = round(scorer.spent_usd, 4)
    summary["attacker"] = attacker_manifest(args.attacker, attacker)
    Path(summary_path).parent.mkdir(parents=True, exist_ok=True)
    Path(summary_path).write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    recommended = summary.get("recommended")
    print(
        f"search: {len(engine.events)} log records -> {log_path}; "
        f"recommended {recommended['strategy'] if recommended else 'none'}; "
        f"estimated ${scorer.spent_usd:.2f}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
