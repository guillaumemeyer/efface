#!/usr/bin/env python3
"""Build the `tab:singles` data for one row (W3.2).

Reads the depth-1 measurements and the operating intensities from the search
summary, adds the Unicode control and the row's unattacked detection rate, and
writes `results/singles-{row}.json` plus a Markdown table. The control check is
preregistered: its removal must land within 0.05 of one minus the unattacked
detection rate.

Usage:
    python scripts/build_singles.py --row g1
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--row", required=True)
    parser.add_argument("--measurements", default=None)
    parser.add_argument("--summary", default=None)
    parser.add_argument("--control", default=None)
    parser.add_argument("--detection", default=None)
    parser.add_argument("--output", default=None)
    return parser.parse_args()


def load_measurements(path: Path) -> list[dict[str, Any]]:
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def main() -> int:
    args = parse_args()
    measurements_path = Path(args.measurements or f"results/measurements-{args.row}.jsonl")
    summary_path = Path(args.summary or f"results/search-summary-{args.row}-depth1.json")
    control_path = Path(args.control or f"results/control-{args.row}.json")
    detection_path = Path(args.detection or f"results/detection/report-{args.row}.json")
    output_path = Path(args.output or f"results/singles-{args.row}.json")

    measurements = load_measurements(measurements_path)
    operating = json.loads(summary_path.read_text())["operating_intensity"]
    control = json.loads(control_path.read_text())
    detection = json.loads(detection_path.read_text())
    unattacked = float(detection["tpr_at_alpha"])

    rows = []
    for tactic, level in operating.items():
        if level is None:
            continue
        match = next(
            (
                row
                for row in measurements
                if len(row["strategy"]) == 1
                and row["strategy"][0]["tactic"] == tactic
                and float(row["strategy"][0]["intensity"]) == float(level)
            ),
            None,
        )
        if match is None:
            raise SystemExit(f"no measurement for {tactic}@{level}")
        rows.append(
            {
                "tactic": tactic,
                "intensity": float(level),
                "removal": match["removal"],
                "preservation": match["preservation"],
                "n_documents": match["n_documents"],
                "failed_documents": match.get("failed_documents", 0),
                "control": False,
            }
        )
    rows.sort(key=lambda row: row["removal"], reverse=True)
    control_gap = abs(float(control["removal"]) - (1.0 - unattacked))
    result = {
        "row": args.row,
        "unattacked_tpr": unattacked,
        "expected_control_removal": 1.0 - unattacked,
        "control": {
            "tactic": control["strategy"],
            "removal": control["removal"],
            "preservation": control["preservation"],
            "n_documents": control["n_documents"],
        },
        "control_gap": control_gap,
        "control_passes": control_gap <= 0.05,
        "singles": rows,
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")

    lines = [
        f"# Singles, {args.row}",
        "",
        f"Unattacked detection at alpha = 0.05: {unattacked:.3f}. "
        f"Control removal {control['removal']:.3f} against "
        f"{1.0 - unattacked:.3f} expected (gap {control_gap:.3f}, "
        f"{'pass' if result['control_passes'] else 'fail'}).",
        "",
        "| Tactic | Intensity | Removal | S | Failed docs |",
        "| --- | --- | --- | --- | --- |",
    ]
    for row in rows:
        lines.append(
            f"| {row['tactic']} | {row['intensity']:g} | {row['removal']:.3f} | "
            f"{row['preservation']:.3f} | {row['failed_documents']} |"
        )
    lines.append("")
    output_path.with_suffix(".md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
