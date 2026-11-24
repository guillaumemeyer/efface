#!/usr/bin/env python3
"""Combine the per-row detection reports into the G2b decision (W2.13).

Reads `report-{row}.json`, `null-{row}.json`, and `calibration-{row}.jsonl`
from `results/detection/`, recomputes the operating points from the fitted null,
and writes `report.md` and `gate.json`. The gate is preregistered: observed TPR
at alpha = 0.05 of at least 0.80, Wilson lower bound at least 0.70, at least 200
documents per row, and at least 200 calibration documents per row.

Usage:
    python scripts/decide_detection.py --rows g1 g2
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from efface.detect import NullModel, pvalue_from_score
from efface.evaluate.stats import wilson_interval


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def row_summary(directory: Path, row: str) -> dict[str, Any]:
    report = load(directory / f"report-{row}.json")
    null_data = load(directory / f"null-{row}.json")
    null = NullModel.from_dict(null_data["null"])
    calibration = null_data["documents"]

    scores = [
        json.loads(line)
        for line in (directory / f"scores-{row}.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    detections = [record["pvalue"] <= 0.05 for record in scores]
    successes = sum(detections)
    low, high = wilson_interval(successes, len(detections))
    tpr_1pct = sum(1 for record in scores if record["pvalue"] <= 0.01) / len(scores)
    calibration_pvalues = [
        pvalue_from_score(float(document["score"]), int(document["n_eff"]), null)
        for document in calibration
    ]
    fpr_05 = sum(1 for value in calibration_pvalues if value <= 0.05) / len(calibration_pvalues)
    fpr_01 = sum(1 for value in calibration_pvalues if value <= 0.01) / len(calibration_pvalues)
    gate = (
        len(scores) >= 200
        and len(calibration) >= 200
        and successes / len(scores) >= 0.80
        and low >= 0.70
    )
    return {
        "row": row,
        "model": report["model"],
        "generated": report["generated_documents"],
        "scored": len(scores),
        "discarded_short": report["discarded_short"],
        "calibration": len(calibration),
        "detected": successes,
        "tpr": successes / len(scores),
        "wilson_low": low,
        "wilson_high": high,
        "tpr_at_1pct_fpr": tpr_1pct,
        "calibration_fpr_at_5pct": fpr_05,
        "calibration_fpr_at_1pct": fpr_01,
        "null": null.to_dict(),
        "gate_passes": gate,
        "domains": report["domains"],
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dir", default="results/detection")
    parser.add_argument("--rows", nargs="+", default=["g1", "g2"])
    return run(parser.parse_args())


def run(args: argparse.Namespace) -> int:
    directory = Path(args.dir)
    rows = [row_summary(directory, row) for row in args.rows]
    passed = all(row["gate_passes"] for row in rows)
    decision = {
        "g2b_passes": passed,
        "rows": rows,
        "criterion": {
            "alpha": 0.05,
            "observed_tpr_floor": 0.80,
            "wilson_lower_floor": 0.70,
            "minimum_documents": 200,
            "minimum_calibration": 200,
        },
        "consequence": (
            "Month 3 attack sweeps may start for every row that passed."
            if passed
            else "An attack sweep on a failing row draws no robustness conclusion."
        ),
    }
    (directory / "gate.json").write_text(
        json.dumps(decision, indent=2) + "\n", encoding="utf-8"
    )

    lines = [
        "# Unattacked detection (W2.13)",
        "",
        "Preregistered gate: observed TPR at α = 0.05 of at least 0.80, Wilson "
        "lower bound at least 0.70, on at least 200 documents and 200 calibration "
        "documents per row. Both operating points use the fitted normal null.",
        "",
        "| Row | Model | Scored | Discarded | Calibration | TPR | Wilson | "
        "TPR@1%FPR | Cal. FPR@5% | Gate |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for row in rows:
        lines.append(
            "| {row} | `{model}` | {scored} | {discarded} | {calibration} | "
            "{tpr:.3f} | {low:.3f}–{high:.3f} | {tpr1:.3f} | {fpr:.3f} | {gate} |".format(
                row=row["row"],
                model=row["model"],
                scored=row["scored"],
                discarded=row["discarded_short"],
                calibration=row["calibration"],
                tpr=row["tpr"],
                low=row["wilson_low"],
                high=row["wilson_high"],
                tpr1=row["tpr_at_1pct_fpr"],
                fpr=row["calibration_fpr_at_5pct"],
                gate="pass" if row["gate_passes"] else "fail",
            )
        )
    lines += [
        "",
        f"**G2b: {'PASS' if passed else 'FAIL'}.** "
        + (
            "Every row may proceed to the attack sweep."
            if passed
            else "Rows that failed stop before W3.2; the paper reports detectability "
            "and draws no robustness conclusion from removal rates."
        ),
        "",
        "Per-domain scored documents:",
        "",
    ]
    for row in rows:
        counts = ", ".join(f"{domain} {count}" for domain, count in row["domains"].items())
        lines.append(f"- `{row['row']}`: {counts}")
    lines += [
        "",
        "Files: `report-{row}.json` (per-row gate), `scores-{row}.jsonl` (one row "
        "per document), `null-{row}.json` (fitted null and calibration scores), "
        "`gate.json` (this decision).",
    ]
    (directory / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
