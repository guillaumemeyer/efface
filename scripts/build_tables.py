#!/usr/bin/env python3
"""Write the LaTeX table fragments for one generator row (W3.3, W4.1).

Reads the depth-1 measurements and the singles file, then writes two complete
table floats to the output directory. Only the columns the result files carry
are emitted: removal, the composite ``S``, and the failed-document count.

Usage:
    python scripts/build_tables.py --row g1
"""

from __future__ import annotations

import argparse
import json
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

CONTROL_TACTIC = "unicode_scrub"
CONTROL_LABEL = "Unicode scrub (control)"
MISSING = "--"

_LATEX_ESCAPES = {
    "\\": r"\textbackslash{}",
    "{": r"\{",
    "}": r"\}",
    "$": r"\$",
    "&": r"\&",
    "#": r"\#",
    "^": r"\textasciicircum{}",
    "_": r"\_",
    "%": r"\%",
    "~": r"\textasciitilde{}",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate LaTeX table fragments from result files."
    )
    parser.add_argument("--row", default="g1")
    parser.add_argument(
        "--measurements",
        default=None,
        help="default: results/measurements-{row}.jsonl",
    )
    parser.add_argument(
        "--singles",
        default=None,
        help="default: results/singles-{row}.json",
    )
    parser.add_argument(
        "--out",
        default="paper/tables",
        help="directory for the generated fragments",
    )
    return parser.parse_args()


def latex_escape(text: str) -> str:
    return "".join(_LATEX_ESCAPES.get(char, char) for char in text)


def display_name(tactic: str) -> str:
    base = tactic.split("@", 1)[0]
    return DISPLAY_NAMES.get(base, base)


def load_measurements(path: Path) -> list[dict[str, Any]]:
    return [
        json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()
    ]


def single_tactic(row: dict[str, Any]) -> tuple[str, float] | None:
    strategy = row["strategy"]
    if len(strategy) != 1:
        return None
    return strategy[0]["tactic"], float(strategy[0]["intensity"])


def format_failed(row: dict[str, Any]) -> str:
    value = row.get("failed_documents")
    return MISSING if value is None else str(int(value))


def singles_float(rows: list[dict[str, Any]]) -> str:
    lines = [
        r"\begin{table}[t]",
        r"\centering",
        r"\small",
        r"\caption{Single tactics at their operating intensity, the setting each "
        r"tactic carries into the search. Removal is the fraction of documents "
        r"whose mark is removed at $\alpha = 0.05$. $S$ is the unweighted mean of "
        r"BERTScore-F1 and COMET; the per-metric decomposition is emitted by the "
        r"evaluation artifact. Failed docs counts documents the attacker or "
        r"detector could not score.}",
        r"\label{tab:singles}",
        r"\setlength{\tabcolsep}{4pt}",
        r"\begin{tabular}{@{}>{\raggedright\arraybackslash}p{4.4cm}ccc@{}}",
        r"\toprule",
        r"Tactic & Removal $\uparrow$ & $S$ $\uparrow$ & Failed docs \\",
        r"\midrule",
    ]
    for row in rows:
        lines.append(
            f"{latex_escape(display_name(row['tactic']))} & "
            f"{row['removal']:.3f} & {row['preservation']:.3f} & "
            f"{format_failed(row)} \\\\"
        )
    lines.extend(
        [
            r"\bottomrule",
            r"\end{tabular}",
            r"\end{table}",
        ]
    )
    return "\n".join(lines) + "\n"


def intensity_float(rows: list[dict[str, Any]], control: dict[str, Any]) -> str:
    lines = [
        r"\begin{table}[t]",
        r"\centering",
        r"\small",
        r"\caption{Depth-1 intensity sweep. Rows are grouped by tactic and sorted "
        r"by intensity within each group; the Unicode scrub is the control and is "
        r"separated at the foot. Removal is the fraction of documents whose mark "
        r"is removed at $\alpha = 0.05$. $S$ is the unweighted mean of "
        r"BERTScore-F1 and COMET. A dash marks a quantity the run did not record.}",
        r"\label{tab:intensity}",
        r"\setlength{\tabcolsep}{4pt}",
        r"\begin{tabular}{@{}>{\raggedright\arraybackslash}p{4.8cm}cccc@{}}",
        r"\toprule",
        r"Tactic & Intensity & Removal $\uparrow$ & $S$ $\uparrow$ & Failed docs \\",
        r"\midrule",
    ]
    for row in rows:
        lines.append(
            f"{latex_escape(display_name(row['tactic']))} & "
            f"{row['intensity']:g} & {row['removal']:.3f} & "
            f"{row['preservation']:.3f} & {format_failed(row)} \\\\"
        )
    lines.extend(
        [
            r"\midrule",
            f"{latex_escape(CONTROL_LABEL)} & {control['intensity']:g} & "
            f"{control['removal']:.3f} & {control['preservation']:.3f} & "
            f"{format_failed(control)} \\\\",
            r"\bottomrule",
            r"\end{tabular}",
            r"\end{table}",
        ]
    )
    return "\n".join(lines) + "\n"


def main() -> int:
    args = parse_args()
    measurements_path = Path(args.measurements or f"results/measurements-{args.row}.jsonl")
    singles_path = Path(args.singles or f"results/singles-{args.row}.json")
    out_dir = Path(args.out)

    measurements = load_measurements(measurements_path)
    singles = json.loads(singles_path.read_text(encoding="utf-8"))

    indexed: dict[tuple[str, float], dict[str, Any]] = {}
    control: dict[str, Any] | None = None
    sweep: list[dict[str, Any]] = []
    for row in measurements:
        pair = single_tactic(row)
        if pair is None:
            continue
        tactic, level = pair
        if tactic == CONTROL_TACTIC:
            if control is not None:
                raise SystemExit(f"multiple {CONTROL_TACTIC} control rows")
            control = {
                "tactic": tactic,
                "intensity": level,
                "removal": float(row["removal"]),
                "preservation": float(row["preservation"]),
                "failed_documents": row.get("failed_documents"),
            }
            continue
        indexed[(tactic, level)] = row
        sweep.append(
            {
                "tactic": tactic,
                "intensity": level,
                "removal": float(row["removal"]),
                "preservation": float(row["preservation"]),
                "failed_documents": row.get("failed_documents"),
            }
        )

    if control is None:
        raise SystemExit(f"no {CONTROL_TACTIC} control row in {measurements_path}")

    selected: list[dict[str, Any]] = []
    for entry in singles["singles"]:
        tactic = entry["tactic"]
        level = float(entry["intensity"])
        if (tactic, level) not in indexed:
            raise SystemExit(f"no measurement for {tactic}@{level}")
        selected.append(
            {
                "tactic": tactic,
                "intensity": level,
                "removal": float(entry["removal"]),
                "preservation": float(entry["preservation"]),
                "failed_documents": entry.get("failed_documents"),
            }
        )

    sweep.sort(key=lambda row: (display_name(row["tactic"]), row["intensity"]))

    out_dir.mkdir(parents=True, exist_ok=True)
    singles_out = out_dir / f"singles-{args.row}.tex"
    intensity_out = out_dir / f"intensity-{args.row}.tex"
    singles_out.write_text(singles_float(selected), encoding="utf-8")
    intensity_out.write_text(intensity_float(sweep, control), encoding="utf-8")

    print(
        f"{singles_out}: {len(selected)} tactic rows; "
        f"{intensity_out}: {len(sweep)} sweep rows plus control"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
