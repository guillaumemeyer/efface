#!/usr/bin/env python3
"""Fit the null on half the calibration documents and score the other half.

Usage:
    python scripts/check_null_calibration.py --row g1
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from efface.detect.markllm import NullModel  # noqa: E402


def split_half(documents: list[dict], tau: float) -> dict:
    ordered = sorted(documents, key=lambda row: row["doc_id"])
    fit = ordered[0::2]
    test = ordered[1::2]
    model = NullModel.fit([(row["score"], row["n_eff"]) for row in fit])
    pvalues = [model.pvalue(row["score"], row["n_eff"]) for row in test]
    return {
        "fit_documents": len(fit),
        "test_documents": len(test),
        "fpr_at_05": sum(1 for p in pvalues if p <= 0.05) / len(pvalues),
        "fpr_at_01": sum(1 for p in pvalues if p <= 0.01) / len(pvalues),
        "mean": model.mean,
        "variance_scale": model.variance_scale,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--row", default="g1")
    parser.add_argument("--input", default=None)
    parser.add_argument("--out", default=None)
    args = parser.parse_args()
    source = Path(args.input or f"results/detection/null-{args.row}.json")
    target = Path(args.out or f"results/detection/null-split-half-{args.row}.json")
    payload = json.loads(source.read_text(encoding="utf-8"))
    result = {"row": args.row, **split_half(payload["documents"], tau=0.05)}
    target.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
