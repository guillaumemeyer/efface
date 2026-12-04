#!/usr/bin/env python3
"""Run the two preregistered search audits (W3.11, W3.12, R4).

``falseskip`` re-measures a sample of the extensions the additive headroom rule
refused, and reports the predicted ``S``, the measured ``S``, and how often the
extension was in fact admissible.

``offbeam`` measures the best pairs the beam of width 8 never extended, and
reports the removal gap to the selected pair.

Both audits measure on the same balanced search-split document set the search
used, so predicted and measured values are comparable. Attack text comes from
the same chain cache where a prefix was already run.

Usage:
    python scripts/run_audits.py falseskip --row g1
    python scripts/run_audits.py offbeam --row g1
"""

from __future__ import annotations

import argparse
import json
import random
import re
import sys
from itertools import permutations
from pathlib import Path
from typing import Any

from efface.attacks import build, needs_model
from efface.attacks.client import OpenAICompatibleChat
from efface.attacks.mlm import RobertaFiller
from efface.chains import ChainExecutor, DiskCache
from efface.config import load
from efface.detect import MarkLLMDetector, NullModel
from efface.evaluate.preservation import BertScore, Comet
from efface.search import load_settings
from efface.search.runner import CorpusScorer, Document, limit_by_prompt
from efface.search.strategy import parse_slug
from efface.watermark import MarkLLMBackend

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_search import CALLS_PER_TACTIC, load_documents, prompt_splits  # noqa: E402

PREDICTED = re.compile(r"predicted ([0-9.]+)")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("kind", choices=["falseskip", "offbeam"])
    parser.add_argument("--row", required=True)
    parser.add_argument("--config", default="configs/generators.yaml")
    parser.add_argument("--search-config", default="configs/search.yaml")
    parser.add_argument("--tactics-config", default="configs/tactics.yaml")
    parser.add_argument("--attackers-config", default="configs/attackers.yaml")
    parser.add_argument("--corpus", default=None)
    parser.add_argument("--prompts", default="data/prompts/all.jsonl")
    parser.add_argument("--markllm-dir", default="~/MarkLLM")
    parser.add_argument("--null", default=None)
    parser.add_argument("--search-log", default=None)
    parser.add_argument("--summary", default=None)
    parser.add_argument(
        "--measurements", default=None, help="baseline measurements for the off-beam set"
    )
    parser.add_argument("--output", default=None, help="audit measurement JSONL")
    parser.add_argument("--report", default=None)
    parser.add_argument("--workers", type=int, default=16)
    parser.add_argument("--metrics-batch", type=int, default=32)
    parser.add_argument("--metric-device", default="cuda")
    parser.add_argument("--mlm-device", default="cuda", choices=["cpu", "cuda"])
    parser.add_argument("--min-tokens", type=int, default=150)
    parser.add_argument("--docs-per-strategy", type=int, default=240)
    parser.add_argument("--attacker", default="qwen36_a3b")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--sample-seed", type=int, default=20261117)
    parser.add_argument("--cache-dir", default=None)
    return parser.parse_args(argv)


def load_log(path: Path) -> list[dict[str, Any]]:
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def false_skip_sample(
    events: list[dict[str, Any]], sample_cap: int, fraction: float
) -> list[dict[str, Any]]:
    """Deterministic sample of headroom refusals: min(cap, 10% of refusals)."""
    refusals = [
        event
        for event in events
        if event.get("event") == "skipped" and event.get("rule") == "headroom"
    ]
    if not refusals:
        return []
    size = min(sample_cap, max(1, int(len(refusals) * fraction)))
    ordered = sorted(refusals, key=lambda event: event["strategy"])
    return random.Random(20261117).sample(ordered, size)


def off_beam_candidates(
    events: list[dict[str, Any]],
    summary: dict[str, Any],
    measured: set[str],
    limit: int,
) -> list[dict[str, Any]]:
    """Best ordered pairs of admissible depth-1 tactics that were never measured."""
    operating = {
        tactic: level
        for tactic, level in summary["operating_intensity"].items()
        if level is not None
    }
    preservation = {
        event["strategy"]: float(event["preservation"])
        for event in events
        if event.get("event") == "evaluated"
    }
    beam_two = set(summary["beams"].get("2", []))
    candidates = []
    for first, second in permutations(sorted(operating), 2):
        slug = f"{first}@{operating[first]:g}+{second}@{operating[second]:g}"
        if slug in measured or slug in beam_two:
            continue
        first_slug = f"{first}@{operating[first]:g}"
        second_slug = f"{second}@{operating[second]:g}"
        if first_slug not in preservation or second_slug not in preservation:
            continue
        predicted = preservation[first_slug] + preservation[second_slug] - 1.0
        candidates.append({"strategy": slug, "predicted_S": predicted})
    candidates.sort(key=lambda entry: (-entry["predicted_S"], entry["strategy"]))
    return candidates[:limit]


def measure(
    chains: list[str], args: argparse.Namespace
) -> tuple[dict[str, Any], CorpusScorer, list[Document]]:
    row = load(args.config)["rows"][args.row]
    corpus = args.corpus or f"results/corpus-{args.row}-full.jsonl"
    backend = MarkLLMBackend(
        markllm_dir=args.markllm_dir,
        model=row["model"],
        revision=row.get("revision"),
        key_seed=int(row.get("key_seed", 20261117)),
    )
    documents = load_documents(
        corpus,
        split="search",
        splits=prompt_splits(args.prompts),
        backend=backend,
        min_tokens=args.min_tokens,
        limit=0,
    )
    documents = limit_by_prompt(documents, args.docs_per_strategy)
    print(f"{args.row} {args.kind}: {len(documents)} search-split documents")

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
        comet=Comet(device=args.metric_device, batch_size=args.metrics_batch, gpus=1),
        output=args.output or f"results/audit-{args.kind}-{args.row}.jsonl",
        workers=args.workers,
        metrics_batch=args.metrics_batch,
        seed=args.seed,
        price_in_per_mtok=float(pricing["input"]),
        price_out_per_mtok=float(pricing["output"]),
        calls_per_tactic=CALLS_PER_TACTIC,
    )
    results = {}
    for chain in chains:
        measurement = scorer(parse_slug(chain))
        results[chain] = {
            "removal": measurement.removal,
            "S": measurement.preservation,
            "n_documents": measurement.n_documents,
        }
    return results, scorer, documents


def run_falseskip(args: argparse.Namespace) -> int:
    log_path = Path(args.search_log or f"results/search-log-{args.row}.json")
    events = load_log(log_path)
    audits = load(args.search_config)["audits"]
    sample = false_skip_sample(
        events,
        int(audits["skipped_extension_sample"]),
        float(audits["skipped_extension_fraction"]),
    )
    refusals = [
        event
        for event in events
        if event.get("event") == "skipped" and event.get("rule") == "headroom"
    ]
    settings = load_settings(args.search_config, args.tactics_config)
    if not sample:
        report = {
            "row": args.row,
            "refusals": len(refusals),
            "sample": [],
            "note": "no headroom refusals",
        }
        Path(args.report or f"results/audit-falseskip-{args.row}.json").write_text(
            json.dumps(report, indent=2) + "\n", encoding="utf-8"
        )
        print(f"{args.row}: no headroom refusals; nothing to audit")
        return 0

    results, _, _ = measure([event["strategy"] for event in sample], args)
    rows = []
    for event in sample:
        match = PREDICTED.search(event.get("detail", ""))
        predicted = float(match.group(1)) if match else None
        measured = results[event["strategy"]]
        rows.append(
            {
                "strategy": event["strategy"],
                "parent": event.get("parent"),
                "predicted_S": predicted,
                "measured_S": measured["S"],
                "measured_removal": measured["removal"],
                "admissible": measured["S"] >= settings.floor_with_tolerance,
                "above_headroom_threshold": (
                    measured["S"] >= settings.floor - settings.headroom_margin
                ),
                "S_delta": measured["S"] - predicted if predicted is not None else None,
            }
        )
    report = {
        "row": args.row,
        "refusals": len(refusals),
        "sample_size": len(rows),
        "floor": settings.floor,
        "epsilon": settings.epsilon,
        "admissible_fraction": sum(1 for row in rows if row["admissible"]) / len(rows),
        "sample": rows,
    }
    Path(args.report or f"results/audit-falseskip-{args.row}.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    for row in rows:
        print(
            f"  {row['strategy']}: predicted {row['predicted_S']:.3f} "
            f"measured {row['measured_S']:.3f} admissible {row['admissible']}"
        )
    print(f"wrote {args.report or f'results/audit-falseskip-{args.row}.json'}")
    return 0


def run_offbeam(args: argparse.Namespace) -> int:
    summary_path = Path(args.summary or f"results/search-summary-{args.row}.json")
    log_path = Path(args.search_log or f"results/search-log-{args.row}.json")
    measurements_path = Path(args.measurements or f"results/measurements-{args.row}.jsonl")
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    events = load_log(log_path)
    audits = load(args.search_config)["audits"]
    measured = set()
    for line in measurements_path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            row = json.loads(line)
            measured.add(
                "+".join(f"{step['tactic']}@{step['intensity']:g}" for step in row["strategy"])
            )
    candidates = off_beam_candidates(events, summary, measured, int(audits["off_beam_pairs"]))
    settings = load_settings(args.search_config, args.tactics_config)
    selected = summary["shortlist"][0]["strategy"]
    results, _, _ = measure([entry["strategy"] for entry in candidates], args)
    rows = []
    for entry in candidates:
        measured_row = results[entry["strategy"]]
        rows.append(
            {
                "strategy": entry["strategy"],
                "predicted_S": entry["predicted_S"],
                "measured_S": measured_row["S"],
                "measured_removal": measured_row["removal"],
                "admissible": measured_row["S"] >= settings.floor_with_tolerance,
                "removal_gap_to_selected": measured_row["removal"]
                - summary["shortlist"][0]["removal"],
            }
        )
    admissible = [row for row in rows if row["admissible"]]
    best = max(admissible, key=lambda row: row["measured_removal"]) if admissible else None
    report = {
        "row": args.row,
        "selected": selected,
        "selected_removal": summary["shortlist"][0]["removal"],
        "pairs_measured": len(rows),
        "pairs": rows,
        "best_admissible_off_beam": best,
        "removal_gap_to_selected": best["measured_removal"] - summary["shortlist"][0]["removal"]
        if best
        else None,
    }
    Path(args.report or f"results/audit-offbeam-{args.row}.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    for row in rows:
        print(
            f"  {row['strategy']}: removal {row['measured_removal']:.3f} "
            f"S {row['measured_S']:.3f} gap {row['removal_gap_to_selected']:+.3f}"
        )
    print(f"wrote {args.report or f'results/audit-offbeam-{args.row}.json'}")
    return 0


def main() -> int:
    args = parse_args()
    return run_falseskip(args) if args.kind == "falseskip" else run_offbeam(args)


if __name__ == "__main__":
    raise SystemExit(main())
