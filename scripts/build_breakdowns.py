#!/usr/bin/env python3
"""Write the per-domain, per-length, and floor-sensitivity data files (W3.7, W3.8).

Reads the per-document rows produced by ``measure_shortlist.py
--document-output`` and the held-out aggregate file. Slices the documents by
domain and by token bucket, and re-applies the preregistration decision rule at
three values of the semantic floor. Output is one JSON file per generator row.

Usage:
    python scripts/build_breakdowns.py --row g1 \
      --documents results/perdoc-holdout-g1.jsonl
"""

from __future__ import annotations

import argparse
import json
import statistics
from pathlib import Path
from typing import Any


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--row", default="g1")
    parser.add_argument("--documents", default=None)
    parser.add_argument("--holdout", default=None)
    parser.add_argument("--out", default=None)
    parser.add_argument("--tau", type=float, default=0.80)
    parser.add_argument("--epsilon", type=float, default=0.02)
    parser.add_argument("--fpr", type=float, default=0.01)
    return parser.parse_args(argv)


def load_documents(path: Path) -> list[dict[str, Any]]:
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def mean(values: list[float]) -> float | None:
    return statistics.fmean(values) if values else None


def summarise(rows: list[dict[str, Any]], fpr: float, tau: float = 0.80) -> dict[str, Any]:
    removed = [bool(row["removed"]) for row in rows]
    scored = [row for row in rows if row.get("pvalue") is not None]
    tpr = (
        sum(1 for row in scored if float(row["pvalue"]) <= fpr) / len(scored)
        if scored
        else None
    )
    return {
        "n": len(rows),
        "removal": sum(removed) / len(removed) if removed else None,
        "tpr_at_fpr": tpr,
        "comet": mean([float(row["comet"]) for row in rows if row.get("comet") is not None]),
        "bertscore": mean(
            [float(row["bertscore"]) for row in rows if row.get("bertscore") is not None]
        ),
        "S": mean([float(row["S"]) for row in rows if row.get("S") is not None]),
        "length_ratio": mean(
            [float(row["length_ratio"]) for row in rows if row.get("length_ratio") is not None]
        ),
        "edit_rate": mean(
            [float(row["edit_rate"]) for row in rows if row.get("edit_rate") is not None]
        ),
        "below_floor_fraction": (
            sum(1 for row in rows if float(row["S"]) < tau) / len(rows) if rows else None
        ),
    }


def choose(
    candidates: list[dict[str, Any]],
    tau: float,
    epsilon: float,
    removal_key: str = "removal",
    s_key: str = "S",
) -> dict[str, Any] | None:
    """Preregistration rule 1 and 3: drop below the floor, then take removal."""
    admissible = [
        entry
        for entry in candidates
        if entry.get(s_key) is not None and float(entry[s_key]) >= tau - epsilon
    ]
    if not admissible:
        return None
    return max(admissible, key=lambda entry: float(entry[removal_key]))


def length_bucket(tokens: int | None) -> str | None:
    if tokens is None:
        return None
    if tokens < 250:
        return "150-249"
    if tokens < 350:
        return "250-349"
    return "350+"


def main() -> int:
    args = parse_args()
    row = args.row
    documents_path = Path(args.documents or f"results/perdoc-holdout-{row}.jsonl")
    holdout_path = Path(args.holdout or f"results/shortlist-holdout-delta-{row}.json")
    out_path = Path(args.out or f"results/breakdown-{row}.json")

    documents = load_documents(documents_path)
    holdout = json.loads(holdout_path.read_text(encoding="utf-8"))

    by_strategy: dict[str, list[dict[str, Any]]] = {}
    for document in documents:
        by_strategy.setdefault(str(document["strategy"]), []).append(document)

    chains = {entry["strategy"]: entry for entry in holdout["chains"]}
    missing = sorted(set(by_strategy) - set(chains))
    if missing:
        raise SystemExit(f"per-document strategies absent from {holdout_path}: {missing}")

    aggregates: dict[str, dict[str, Any]] = {}
    for slug, rows in by_strategy.items():
        aggregates[slug] = {
            "strategy": slug,
            "removal": chains[slug]["full_removal"],
            "S": chains[slug]["full_preservation"],
            "search_removal": chains[slug].get("subset_removal"),
            "search_S": chains[slug].get("subset_preservation"),
            **summarise(rows, args.fpr, args.tau),
        }

    # Decision rule 3 selects on the search split; rule 4 reports the held-out
    # numbers. The per-domain table is descriptive and selects within a domain
    # on the held-out rows it reports.
    heldout = list(aggregates.values())
    search = [entry for entry in heldout if entry["search_S"] is not None]
    if not search:
        raise SystemExit(f"{holdout_path} carries no search-split values")
    recommended = choose(
        search, args.tau, args.epsilon, removal_key="search_removal", s_key="search_S"
    )
    if recommended is None:
        raise SystemExit(f"no chain clears tau - epsilon on the search split at {args.tau}")

    # Floor sensitivity, re-applying the selection on the search split.
    tau_rows = []
    for tau in (args.tau - 0.05, args.tau, args.tau + 0.05):
        chosen = choose(
            search, tau, args.epsilon, removal_key="search_removal", s_key="search_S"
        )
        tau_rows.append(
            {
                "tau": round(tau, 4),
                "chain": chosen["strategy"] if chosen else None,
                "search_S": chosen["search_S"] if chosen else None,
                "removal": chosen["removal"] if chosen else None,
                "S": chosen["S"] if chosen else None,
                "comet": chosen["comet"] if chosen else None,
                "below_floor_fraction": (
                    sum(
                        1
                        for row in by_strategy[chosen["strategy"]]
                        if row.get("S") is not None and float(row["S"]) < tau
                    )
                    / len(by_strategy[chosen["strategy"]])
                    if chosen
                    else None
                ),
            }
        )

    # Per domain: the recommendation re-applied inside each domain.
    domains = sorted({document["domain"] for document in documents})
    domain_rows = []
    for domain in domains:
        candidates = []
        for slug, rows in by_strategy.items():
            subset = [row for row in rows if row["domain"] == domain]
            if not subset:
                continue
            summary = summarise(subset, args.fpr)
            candidates.append(
                {"strategy": slug, "removal": summary["removal"], "S": summary["S"], **summary}
            )
        chosen = choose(candidates, args.tau, args.epsilon)
        domain_rows.append(
            {
                "domain": domain,
                "n": summarise([r for r in documents if r["domain"] == domain], args.fpr)["n"],
                "chain": chosen["strategy"] if chosen else None,
                "removal": chosen["removal"] if chosen else None,
                "S": chosen["S"] if chosen else None,
                "comet": chosen["comet"] if chosen else None,
                "tpr_at_fpr": chosen["tpr_at_fpr"] if chosen else None,
            }
        )

    # Per length bucket, for the row-level recommendation.
    recommended_rows = by_strategy[recommended["strategy"]]
    buckets = ["150-249", "250-349", "350+"]
    length_rows = []
    for bucket in buckets:
        subset = [row for row in recommended_rows if length_bucket(row.get("tokens")) == bucket]
        summary = summarise(subset, args.fpr) if subset else {"n": 0}
        length_rows.append({"bucket": bucket, **summary})

    report = {
        "row": row,
        "split": "holdout",
        "tau": args.tau,
        "epsilon": args.epsilon,
        "fpr": args.fpr,
        "n_documents": len(by_strategy[recommended["strategy"]]),
        "n_prompts": len({row["prompt_id"] for row in by_strategy[recommended["strategy"]]}),
        "recommended": recommended,
        "below_floor_fraction": tau_rows[1]["below_floor_fraction"],
        "chains": sorted(aggregates.values(), key=lambda entry: -entry["removal"]),
        "tau_sensitivity": tau_rows,
        "domains": domain_rows,
        "length": length_rows,
    }
    out_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    print(
        f"recommended: {recommended['strategy']} "
        f"removal {recommended['removal']:.3f} S {recommended['S']:.3f}"
    )
    print("tau:")
    for entry in tau_rows:
        chain = entry["chain"] or "none admissible"
        print(f"  {entry['tau']:.2f}: {chain}")
    print("domains:")
    for entry in domain_rows:
        print(f"  {entry['domain']}: {entry['chain']}")
    print("length:")
    for entry in length_rows:
        print(
            f"  {entry['bucket']}: n {entry.get('n', 0)} removal "
            f"{entry.get('removal')} comet {entry.get('comet')}"
        )
    print(f"wrote {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
