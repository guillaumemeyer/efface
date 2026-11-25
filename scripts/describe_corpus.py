#!/usr/bin/env python3
"""Describe a generated corpus: counts, hashes, token lengths, exclusions.

Writes `results/corpus-manifest.json` with one entry per generator row, as
required by W3.1. Token counts use the row's tokenizer without loading weights.

Usage:
    python scripts/describe_corpus.py --rows g1 g2
"""

from __future__ import annotations

import argparse
import hashlib
import json
import statistics
from collections import Counter
from pathlib import Path
from typing import Any

from efface.config import load
from efface.watermark import read_jsonl


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/generators.yaml")
    parser.add_argument("--rows", nargs="+", default=["g1", "g2"])
    parser.add_argument("--corpus-dir", default="results")
    parser.add_argument("--min-tokens", type=int, default=150)
    parser.add_argument("--output", default="results/corpus-manifest.json")
    return parser.parse_args()


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def describe(path: Path, row: dict[str, Any], min_tokens: int) -> dict[str, Any]:
    from transformers import AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(row["model"])
    records = list(read_jsonl(path))
    tokens = [
        len(tokenizer(record["text"], add_special_tokens=False)["input_ids"])
        for record in records
    ]
    below = sum(1 for value in tokens if value < min_tokens)
    doc_ids = [record["doc_id"] for record in records]
    return {
        "path": str(path),
        "sha256": digest(path),
        "model": row["model"],
        "scheme": row["scheme"],
        "records": len(records),
        "unique_doc_ids": len(set(doc_ids)),
        "prompts": len({record["prompt_id"] for record in records}),
        "keys": dict(Counter(record["key"] for record in records)),
        "domains": dict(Counter(record["domain"] for record in records)),
        "batch_sizes": sorted({record["manifest"].get("batch_size") for record in records}),
        "efface_sha": sorted({record["manifest"].get("efface_sha") for record in records}),
        "tokens": {
            "min": min(tokens),
            "median": statistics.median(tokens),
            "max": max(tokens),
            "below_minimum": below,
            "minimum": min_tokens,
        },
        "usable_documents": len(records) - below,
    }


def main() -> int:
    args = parse_args()
    rows = load(args.config)["rows"]
    manifest = {
        "min_tokens": args.min_tokens,
        "rows": {
            name: describe(
                Path(args.corpus_dir) / f"corpus-{name}-full.jsonl",
                rows[name],
                args.min_tokens,
            )
            for name in args.rows
        },
    }
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
