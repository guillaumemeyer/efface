#!/usr/bin/env python3
"""Build the cost and runtime log for one generator row (W3.9).

Sums the estimated API cost from the measurement JSONL, copies the evaluated
count and cost from the search summary, records the control result, and writes
one JSON document. Wall clock is included only when both --start and --end (ISO
8601) are given; GPU hours are not instrumented.

Usage:
    python scripts/build_runlog.py --row g1
"""

from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

COST_TOLERANCE_USD = 0.01


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--row", required=True)
    parser.add_argument("--measurements", default=None)
    parser.add_argument("--summary", default=None)
    parser.add_argument("--control", default=None)
    parser.add_argument("--start", default=None)
    parser.add_argument("--end", default=None)
    parser.add_argument("--out", default=None)
    parser.add_argument("--notes", action="append", default=[])
    return parser.parse_args()


def load_measurements(path: Path) -> list[dict[str, Any]]:
    rows = [
        json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()
    ]
    if not rows:
        raise SystemExit(f"no measurements in {path}")
    for row in rows:
        if "estimated_cost_usd" not in row:
            raise SystemExit(f"measurement row without estimated_cost_usd: {row.get('strategy')}")
    return rows


def document_counts(rows: list[dict[str, Any]]) -> dict[str, Any]:
    documents = {int(row["n_documents"]) for row in rows}
    prompts = {int(row["n_prompts"]) for row in rows}
    if len(documents) != 1 or len(prompts) != 1:
        raise SystemExit(
            f"measurement rows disagree on corpus size: {sorted(documents)} documents, "
            f"{sorted(prompts)} prompts"
        )
    hashes = {row.get("document_set_sha256") for row in rows}
    return {
        "n_documents": documents.pop(),
        "n_prompts": prompts.pop(),
        "failed_document_attacks": sum(int(row.get("failed_documents", 0)) for row in rows),
        "document_set_sha256": hashes.pop() if len(hashes) == 1 else None,
    }


def parse_instant(value: str, flag: str) -> datetime:
    try:
        instant = datetime.fromisoformat(value)
    except ValueError as error:
        raise SystemExit(f"{flag} is not ISO 8601: {value}") from error
    if instant.tzinfo is None:
        instant = instant.replace(tzinfo=UTC)
    return instant


def wall_clock_seconds(start: str | None, end: str | None) -> float | None:
    if start is None and end is None:
        return None
    if start is None or end is None:
        raise SystemExit("--start and --end must be supplied together")
    begin = parse_instant(start, "--start")
    finish = parse_instant(end, "--end")
    seconds = (finish - begin).total_seconds()
    if seconds < 0:
        raise SystemExit("--end precedes --start")
    return seconds


def main() -> int:
    args = parse_args()
    measurements_path = Path(args.measurements or f"results/measurements-{args.row}.jsonl")
    summary_path = Path(args.summary) if args.summary else None
    control_path = Path(args.control) if args.control else None
    output_path = Path(args.out or "results/runlog.json")

    measurements = load_measurements(measurements_path)
    sources = [str(measurements_path)]
    total_cost = sum(float(row["estimated_cost_usd"]) for row in measurements)

    evaluated = None
    summary_cost = None
    if summary_path is not None:
        summary = json.loads(summary_path.read_text(encoding="utf-8"))
        evaluated = summary.get("evaluated")
        summary_cost = summary.get("estimated_cost_usd")
        sources.append(str(summary_path))

    control = None
    if control_path is not None:
        control_row = json.loads(control_path.read_text(encoding="utf-8"))
        if control_row.get("row") not in (None, args.row):
            raise SystemExit(f"{control_path} is for row {control_row['row']}, not {args.row}")
        control = {
            "strategy": control_row.get("strategy"),
            "removal": control_row["removal"],
            "preservation": control_row["preservation"],
            "n_documents": control_row.get("n_documents"),
        }
        sources.append(str(control_path))

    difference = None if summary_cost is None else total_cost - float(summary_cost)
    matches = None if difference is None else abs(difference) <= COST_TOLERANCE_USD
    result = {
        "generated_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "sources": sources,
        "row": args.row,
        "documents": document_counts(measurements),
        "measurements": len(measurements),
        "evaluated": evaluated,
        "estimated_cost_usd": round(total_cost, 4),
        "summary_estimated_cost_usd": summary_cost,
        "cost_difference_usd": None if difference is None else round(difference, 6),
        "cost_matches_summary": matches,
        "control": control,
        "wall_clock_seconds": wall_clock_seconds(args.start, args.end),
        "notes": list(args.notes),
    }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
