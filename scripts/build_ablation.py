#!/usr/bin/env python3
"""Build the second-attacker ablation table (W3.10).

Reads the held-out Qwen measurements, the Qwen control run, and the Mistral
re-run, then writes one JSON report and one LaTeX fragment per generator row.
The rank correlation is Spearman's rho over the seven rows, with tied values
averaged.

Usage:
    python scripts/build_ablation.py --row g1
"""

from __future__ import annotations

import argparse
import json
import statistics
from pathlib import Path
from typing import Any

DISPLAY_NAMES = {
    "instruction_paraphrase": "Instruction paraphrase",
    "discourse_paraphrase": "Discourse paraphrase",
    "mlm_infill": "Masked-LM infilling",
    "style_normalisation": "Style normalisation",
    "document_rewrite": "Document rewrite",
    "backtranslate_single": "Single-pivot back-translation",
    "backtranslate_multi": "Multi-hop back-translation",
    "crosslingual_generation": "Cross-lingual generation",
    "synonym_substitution": "Synonym substitution",
    "random_edits": "Random word edits",
    "typo_noise": "Typo and noise injection",
    "regeneration": "Non-origin regeneration",
    "unicode_scrub": "Unicode scrub",
}


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--row", default="g1")
    parser.add_argument("--qwen", default=None)
    parser.add_argument("--qwen-control", default=None)
    parser.add_argument("--mistral", default=None)
    parser.add_argument("--out", default=None)
    parser.add_argument("--table", default="paper/tables")
    parser.add_argument("--rank", type=int, default=5)
    return parser.parse_args(argv)


def load_jsonl(path: Path) -> dict[str, dict[str, Any]]:
    rows = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        slug = "+".join(f"{step['tactic']}@{step['intensity']:g}" for step in row["strategy"])
        rows[slug] = row
    return rows


def chain_display(slug: str) -> str:
    parts = []
    for step in slug.split("+"):
        tactic, _, level = step.partition("@")
        text = DISPLAY_NAMES.get(tactic, tactic)
        if level:
            value = float(level)
            if abs(value - 1.0) > 1e-9:
                text = f"{text} {value:g}"
        parts.append(text)
    return " + ".join(parts)


def average_ranks(values: list[float]) -> list[float]:
    order = sorted(range(len(values)), key=lambda index: values[index])
    ranks = [0.0] * len(values)
    index = 0
    while index < len(order):
        end = index
        while end + 1 < len(order) and values[order[end + 1]] == values[order[index]]:
            end += 1
        rank = (index + end) / 2.0 + 1.0
        for position in range(index, end + 1):
            ranks[order[position]] = rank
        index = end + 1
    return ranks


def spearman(left: list[float], right: list[float]) -> float:
    a = average_ranks(left)
    b = average_ranks(right)
    mean_a = statistics.fmean(a)
    mean_b = statistics.fmean(b)
    numerator = sum((x - mean_a) * (y - mean_b) for x, y in zip(a, b, strict=True))
    denominator = (
        sum((x - mean_a) ** 2 for x in a) * sum((y - mean_b) ** 2 for y in b)
    ) ** 0.5
    return numerator / denominator if denominator else 0.0


def main() -> int:
    args = parse_args()
    row = args.row
    qwen_path = Path(args.qwen or f"results/shortlist-holdout-delta-{row}.json")
    control_path = Path(args.qwen_control or f"results/ablation-qwen-control-{row}.json")
    mistral_path = Path(args.mistral or f"results/ablation-{row}.jsonl")
    out_path = Path(args.out or f"results/ablation-{row}.json")
    table_dir = Path(args.table)

    qwen_doc = json.loads(qwen_path.read_text())
    qwen = {
        entry["strategy"]: entry["full_removal"] for entry in qwen_doc["chains"]
    }
    qwen.update(
        {
            entry["strategy"]: entry["full_removal"]
            for entry in json.loads(control_path.read_text())["chains"]
        }
    )
    mistral = load_jsonl(mistral_path)

    shortlist = [entry["strategy"] for entry in qwen_doc["chains"]]
    single = [slug for slug in shortlist if slug.count("+") == 0][0]
    rows = [slug for slug in shortlist if slug != single][: args.rank]
    rows.append(single)
    rows.append("unicode_scrub@1")

    report_rows = []
    for slug in rows:
        if slug not in mistral:
            raise SystemExit(f"no Mistral measurement for {slug}")
        qwen_removal = float(qwen[slug])
        mistral_removal = float(mistral[slug]["removal"])
        report_rows.append(
            {
                "strategy": slug,
                "qwen_removal": qwen_removal,
                "mistral_removal": mistral_removal,
                "delta": mistral_removal - qwen_removal,
                "mistral_S": float(mistral[slug]["preservation"]),
            }
        )

    rho = spearman(
        [entry["qwen_removal"] for entry in report_rows],
        [entry["mistral_removal"] for entry in report_rows],
    )
    max_delta = max(report_rows, key=lambda entry: abs(entry["delta"]))
    report = {
        "row": row,
        "rows": report_rows,
        "spearman_rho": rho,
        "max_abs_delta": abs(max_delta["delta"]),
        "max_abs_delta_chain": max_delta["strategy"],
    }
    out_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    table_dir.mkdir(parents=True, exist_ok=True)
    table_path = table_dir / f"ablation-{row}.tex"
    lines = [
        r"\begin{table}[t]",
        r"\centering",
        r"\small",
        rf"\caption{{Removal under the search attacker and the second attacker on the "
        rf"held-out split ({row.upper()}). $\Delta$ is second-attacker removal minus "
        r"search-attacker removal.}",
        r"\label{tab:ablation-" + row + "}",
        r"\begin{tabular}{@{}>{\raggedright\arraybackslash}p{5.6cm}ccc@{}}",
        r"\toprule",
        r"Chain & Removal (Qwen) & Removal (Mistral) & $\Delta$ \\",
        r"\midrule",
    ]
    for entry in report_rows:
        lines.append(
            f"{chain_display(entry['strategy'])} & {entry['qwen_removal']:.3f} & "
            f"{entry['mistral_removal']:.3f} & {entry['delta']:+.3f} \\\\"
        )
    lines.extend([r"\bottomrule", r"\end{tabular}", r"\end{table}"])
    table_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    for entry in report_rows:
        print(
            f"  {entry['strategy']}: qwen {entry['qwen_removal']:.3f} "
            f"mistral {entry['mistral_removal']:.3f} delta {entry['delta']:+.3f}"
        )
    print(f"rho {rho:.3f}; max |delta| {abs(max_delta['delta']):.3f} on {max_delta['strategy']}")
    print(f"wrote {out_path} and {table_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
