#!/usr/bin/env python3
"""Measure the frozen transfer cells on one arm.

Usage:
    python scripts/measure_transfer.py --arm vllm_gumbel
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from efface.attacks import build, needs_model  # noqa: E402
from efface.attacks.client import OpenAICompatibleChat  # noqa: E402
from efface.attacks.mlm import RobertaFiller  # noqa: E402
from efface.chains import ChainExecutor, DiskCache  # noqa: E402
from efface.cli import _build_detector  # noqa: E402
from efface.config import load, search_attacker  # noqa: E402
from efface.evaluate.preservation import BertScore, Comet  # noqa: E402
from efface.search.runner import CorpusScorer, Document  # noqa: E402
from efface.search.strategy import parse_strategy  # noqa: E402
from efface.watermark import read_jsonl  # noqa: E402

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

TOKENIZER_MODEL = "HuggingFaceTB/SmolLM2-1.7B-Instruct"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/transfer.yaml")
    parser.add_argument("--generators", default="configs/generators.yaml")
    parser.add_argument(
        "--arm", required=True, choices=["synthid", "vllm_gumbel", "mistral_keyrings"]
    )
    parser.add_argument("--attacker", default=search_attacker())
    parser.add_argument("--workers", type=int, default=16)
    parser.add_argument("--metrics-batch", type=int, default=16)
    parser.add_argument("--metric-device", default="cuda")
    parser.add_argument("--comet-gpus", type=int, default=1)
    parser.add_argument("--mlm-device", default="cuda")
    parser.add_argument("--markllm-dir", default="~/MarkLLM")
    parser.add_argument("--null", default="results/detection/null-g2.json")
    return parser.parse_args()


def main() -> int:
    from transformers import AutoTokenizer

    args = parse_args()
    config = load(args.config)
    arm = config["arms"][args.arm]
    out_dir = Path("results/transfer") / args.arm
    out_dir.mkdir(parents=True, exist_ok=True)

    detector = _build_detector(
        argparse.Namespace(
            config=args.generators,
            row=arm["row"],
            markllm_dir=args.markllm_dir,
            null=args.null,
        )
    )

    splits = {
        str(p["prompt_id"]): str(p.get("split", ""))
        for p in read_jsonl(config["prompts"])
    }
    tokenizer = AutoTokenizer.from_pretrained(TOKENIZER_MODEL)
    documents = []
    for record in read_jsonl(arm["corpus"]):
        if splits.get(str(record["prompt_id"]), "") != config["split"]:
            continue
        text = str(record["text"])
        tokens = len(tokenizer(text, add_special_tokens=False)["input_ids"])
        if tokens < int(config["min_tokens"]):
            continue
        documents.append(
            Document(
                doc_id=str(record["doc_id"]),
                prompt_id=str(record["prompt_id"]),
                domain=str(record.get("domain", "")),
                key=int(record["key"]),
                text=text,
                tokens=tokens,
            )
        )
    print(f"{args.arm}: {len(documents)} documents")
    if not documents:
        raise SystemExit("no documents")

    attacker = load("configs/attackers.yaml")["attackers"][args.attacker]
    provider = attacker["provider"]
    chat = OpenAICompatibleChat.from_env(
        base_url_env=provider["base_url_env"],
        api_key_env=provider["api_key_env"],
        model=attacker["model"],
        temperature=float(attacker.get("temperature", 0.9)),
        timeout=float(attacker.get("timeout", 120.0)),
        max_tokens=attacker.get("max_tokens"),
        extra_body=attacker.get("extra_body"),
    )
    settings = load("configs/tactics.yaml").get("tactics", {})
    filler = RobertaFiller(device=args.mlm_device)

    def make_attack(name: str):
        return build(
            name,
            chat=chat if needs_model(name) else None,
            filler=filler if name == "mlm_infill" else None,
            settings=settings.get(name, {}),
        )

    executor = ChainExecutor(
        make_attack,
        cache=DiskCache(f"results/cache-{args.arm}-{args.attacker}"),
        seed=0,
        namespace=f"{attacker['model']}@{attacker.get('snapshot', 'unpinned')}",
    )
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
        output=out_dir / "measurements.jsonl",
        workers=args.workers,
        metrics_batch=args.metrics_batch,
        calls_per_tactic=CALLS_PER_TACTIC,
        document_output=out_dir / "documents.jsonl",
    )
    for slug in config["cells"]:
        scorer(
            parse_strategy(slug.replace("+", ","), allow_control=True)
        )
    print(f"wrote {out_dir / 'measurements.jsonl'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
