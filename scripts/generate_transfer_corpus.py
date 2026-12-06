#!/usr/bin/env python3
"""Generate one transfer arm: the watermarked corpus, or its control.

Resumable. An existing file with the expected number of records is reused.

Usage:
    python scripts/generate_transfer_corpus.py --arm vllm_gumbel
    python scripts/generate_transfer_corpus.py --arm vllm_gumbel --unwatermarked
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from efface.cli import _build_generator  # noqa: E402
from efface.config import load  # noqa: E402
from efface.watermark import generate_corpus, read_jsonl  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/transfer.yaml")
    parser.add_argument("--generators", default="configs/generators.yaml")
    parser.add_argument(
        "--arm", required=True, choices=["synthid", "vllm_gumbel", "mistral_keyrings"]
    )
    parser.add_argument("--unwatermarked", action="store_true")
    parser.add_argument("--markllm-dir", default="~/MarkLLM")
    parser.add_argument("--force", action="store_true")
    return parser.parse_args()


def select_prompts(path: str, *, split: str, per_domain: int) -> list[dict]:
    chosen: dict[str, int] = {}
    selected = []
    for prompt in read_jsonl(path):
        if prompt.get("split") != split:
            continue
        domain = str(prompt["domain"])
        if chosen.get(domain, 0) >= per_domain:
            continue
        chosen[domain] = chosen.get(domain, 0) + 1
        selected.append(prompt)
    return selected


def main() -> int:
    args = parse_args()
    config = load(args.config)
    row = load(args.generators)["rows"][config["arms"][args.arm]["row"]]
    if args.unwatermarked and row["scheme"] == "markllm-synthid":
        raise SystemExit(
            "the MarkLLM generator has no unmarked mode in this path. "
            "Skip the control corpus for the SynthID arm."
        )
    prompts = select_prompts(
        config["prompts"], split=config["split"], per_domain=int(config["per_domain"])
    )
    out_dir = Path("results/transfer") / args.arm
    out_dir.mkdir(parents=True, exist_ok=True)
    output = out_dir / ("control.jsonl" if args.unwatermarked else "corpus.jsonl")
    expected = len(prompts) * len(row["keys"])
    if output.exists() and not args.force:
        existing = list(read_jsonl(output))
        if len(existing) >= expected:
            print(f"{output} exists with {len(existing)} records")
            return 0
    generator = _build_generator(row, args)
    written = 0
    with output.open("w", encoding="utf-8") as handle:
        for record in generate_corpus(
            prompts=prompts,
            row=row,
            generator=generator,
            config_path=args.generators,
            markllm_dir=None,
            model_revision=row.get("revision"),
            seed=0,
            batch_size=int(row.get("batch_size", 1)),
        ):
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
            handle.flush()
            written += 1
            if written % 20 == 0:
                print(f"{args.arm}: {written}/{expected}", flush=True)
    print(f"{args.arm}: wrote {written} records to {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
