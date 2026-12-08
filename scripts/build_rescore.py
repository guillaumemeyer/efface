#!/usr/bin/env python3
"""Build the shortlist re-score table from a delta report.

Reads ``results/shortlist-search-delta-<row>.json`` and writes
``paper/tables/rescore-<row>.tex``. The report holds each shortlisted chain
measured on the fixed 240-document subset and on the full search split.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

SHORT = {
    "instruction_paraphrase": "Instruction paraphrase",
    "discourse_paraphrase": "Discourse paraphrase",
    "backtranslate_single": "Single-pivot back-translation",
    "backtranslate_multi": "Multi-hop back-translation",
    "synonym_substitution": "Synonym substitution",
    "random_edits": "Random word edits",
    "typo_noise": "Typo and noise injection",
    "mlm_infill": "Masked-LM infilling",
    "style_normalisation": "Style normalisation",
    "document_rewrite": "Document rewrite",
    "crosslingual_generation": "Cross-lingual generation",
    "regeneration": "Non-origin regeneration",
}


def chain_label(slug: str) -> str:
    parts = []
    for step in slug.split("+"):
        name, _, intensity = step.partition("@")
        label = SHORT.get(name, name)
        if intensity and float(intensity) != 1.0:
            label = f"{label} {intensity}"
        parts.append(label)
    return " + ".join(parts)


def value(x: float | None) -> str:
    return "--" if x is None else f"{x:.3f}"


def delta(x: float | None) -> str:
    return "--" if x is None else f"{x:+.3f}"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--row", required=True)
    parser.add_argument("--report", default=None)
    parser.add_argument("--out", default="paper/tables")
    args = parser.parse_args()

    path = Path(args.report or f"results/shortlist-search-delta-{args.row}.json")
    report = json.loads(path.read_text(encoding="utf-8"))
    out = Path(args.out) / f"rescore-{args.row}.tex"
    out.parent.mkdir(parents=True, exist_ok=True)

    lines = [
        r"\begin{table}[t]",
        r"\centering",
        r"\small",
        rf"\caption{{Shortlisted chains on the fixed 240-document subset and on the"
        rf" full search split ({args.row.upper()}). $\Delta$ is the full split minus"
        r" the subset. The search selected on the subset.}",
        rf"\label{{tab:rescore-{args.row}}}",
        r"\setlength{\tabcolsep}{4pt}",
        r"\begin{tabular}{@{}>{\raggedright\arraybackslash}p{5.6cm}cccccc@{}}",
        r"\toprule",
        r"Chain & Subset & Full & $\Delta$ & Subset & Full & $\Delta$ \\",
        r" & removal & removal & removal & $S$ & $S$ & $S$ \\",
        r"\midrule",
    ]
    for chain in report["chains"]:
        lines.append(
            " & ".join(
                [
                    chain_label(chain["strategy"]),
                    value(chain["subset_removal"]),
                    value(chain["full_removal"]),
                    delta(chain["removal_delta"]),
                    value(chain["subset_preservation"]),
                    value(chain["full_preservation"]),
                    delta(chain["preservation_delta"]),
                ]
            )
            + r" \\"
        )
    lines += [
        r"\bottomrule",
        r"\end{tabular}",
        r"\end{table}",
        "",
    ]
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"wrote {out} ({len(report['chains'])} chains, {report['n_documents']} documents)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
