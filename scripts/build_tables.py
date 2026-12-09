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
import math
import random
from pathlib import Path
from typing import Any

BOOTSTRAP_DRAWS = 2000
SEED = 20261117
ROW_END = ' ' + chr(92) * 2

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

DOMAIN_NAMES = {
    "news": "News writing",
    "long_form_qa": "Long-form QA",
    "creative_writing": "Creative writing",
    "markmywords": "MarkMyWords tasks",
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
    parser.add_argument(
        "--breakdown",
        default=None,
        help="default: results/breakdown-{row}.json",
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


# Depth-2 and depth-3 chain names are too long for an ``l`` column: the table
# then runs past the text block. ``tabularx`` gives the chain column the
# leftover width and wraps it; the numeric columns stay centred. The
# ``tabularxcolumn`` redefinition centres the wrapped cell vertically so the
# numbers line up with the middle line of a multi-line chain.
CHAIN_TABLE_OPEN = (
    r"\begin{table}[t]",
    r"\centering",
    r"\footnotesize",
    r"\setlength{\tabcolsep}{4pt}",
)
CHAIN_TABLE_START = (
    r"\renewcommand{\tabularxcolumn}[1]{m{#1}}",
    r"\begin{tabularx}{\textwidth}{@{}c >{\raggedright\arraybackslash}X ccccc@{}}",
    r"\toprule",
)
CHAIN_TABLE_CLOSE = (r"\bottomrule", r"\end{tabularx}", r"\end{table}")
def chain_header() -> str:
    """Header row for the chain tables, built without escape ambiguity."""
    pct = r"$\pm$95\% CI"
    return (
        r"Rank & Chain & Removal " + pct + r" $\uparrow$ & "
        + r"$S$ " + pct + r" $\uparrow$ & "
        + r"Residual TPR@1\%FPR $\downarrow$ & Length ratio & "
        + r"Below $\tau$ $\downarrow$" + ROW_END
    )


def chain_display(slug: str | None) -> str:
    if not slug:
        return "none admissible"
    parts = []
    for step in slug.split("+"):
        tactic, _, level = step.partition("@")
        text = display_name(tactic)
        if level:
            value = float(level)
            if abs(value - 1.0) > 1e-9:
                text = f"{text} {value:g}"
        parts.append(text)
    return " + ".join(parts)


def run(value: float | None, digits: int = 3) -> str:
    return MISSING if value is None else f"{float(value):.{digits}f}"


def wilson(successes: float, n: int, z: float = 1.96) -> tuple[float, float]:
    """Wilson score interval for a proportion."""
    if n <= 0:
        return (math.nan, math.nan)
    p = successes / n
    denominator = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denominator
    margin = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denominator
    return (max(0.0, centre - margin), min(1.0, centre + margin))


def interval(low: float | None, high: float | None, digits: int = 3) -> str:
    if low is None or high is None or math.isnan(low) or math.isnan(high):
        return MISSING
    return f"[{low:.{digits}f}, {high:.{digits}f}]"


def pm(low: float | None, high: float | None) -> str:
    """Half-width form of a 95% interval, for the narrow chain tables."""
    if low is None or high is None or math.isnan(low) or math.isnan(high):
        return MISSING
    width = (high - low) / 2
    return f"$\pm${width:.3f}"


def prompt_intervals(path: Path) -> dict[str, dict[str, tuple[float, float]]]:
    """Prompt-clustered bootstrap intervals per strategy, from per-document rows.

    Returns {strategy: {"removal": (low, high), "S": (low, high)}}. The bootstrap
    resamples prompts, because the three documents of one prompt are repeated
    measurements. Missing file or strategies fall back to no interval.
    """
    if not path.exists():
        return {}
    prompts: dict[str, dict[str, list[tuple[float, float]]]] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        prompts.setdefault(str(row["strategy"]), {}).setdefault(
            str(row["prompt_id"]), []
        ).append((float(row["removed"]), float(row["S"])))
    rng = random.Random(SEED)
    intervals: dict[str, dict[str, tuple[float, float]]] = {}
    for strategy, by_prompt in prompts.items():
        clusters = list(by_prompt.values())
        count = len(clusters)
        removal_means: list[float] = []
        score_means: list[float] = []
        for _ in range(BOOTSTRAP_DRAWS):
            picked = [clusters[rng.randrange(count)] for _ in range(count)]
            removal_means.append(sum(r for c in picked for r, _ in c) / (count * 3))
            score_means.append(sum(s for c in picked for _, s in c) / (count * 3))
        removal_means.sort()
        score_means.sort()
        low_index = int(0.025 * BOOTSTRAP_DRAWS)
        high_index = int(0.975 * BOOTSTRAP_DRAWS) - 1
        intervals[strategy] = {
            "removal": (removal_means[low_index], removal_means[high_index]),
            "S": (score_means[low_index], score_means[high_index]),
        }
    return intervals


def pairs_float(
    data: dict[str, Any], depth: int = 2, cis: dict[str, Any] | None = None
) -> str:
    row_name = data["row"]
    cis = cis or {}
    chains = [entry for entry in data["chains"] if entry["strategy"].count("+") + 1 == depth]
    chains.sort(key=lambda entry: -float(entry["removal"]))
    prompts = int(data.get("n_prompts") or 0)
    lines = [
        *CHAIN_TABLE_OPEN,
        rf"\caption{{Best ordered pairs on the held-out split ({row_name.upper()}), ranked by "
        rf"removal rate. {int(data.get('n_documents', 0))} documents, {prompts} prompts. "
        r"$\pm$ is the half-width of the prompt-clustered $95\%$ "
        r"bootstrap. Residual TPR is read from the "
        r"parametric null at a $1\%$ false-positive rate.}",
        r"\label{tab:pairs-" + row_name + "}",
        *CHAIN_TABLE_START,
        chain_header(),
        r"\midrule",
    ]
    for rank, entry in enumerate(chains, start=1):
        chain_ci = cis.get(entry["strategy"], {})
        lines.append(
            f"{rank} & {latex_escape(chain_display(entry['strategy']))} & "
            f"{run(entry['removal'])} {pm(*chain_ci.get('removal', (None, None)))} & "
            f"{run(entry.get('S'))} {pm(*chain_ci.get('S', (None, None)))} & "
            f"{run(entry.get('tpr_at_fpr'))} & {run(entry.get('length_ratio'))} & "
            f"{run(entry.get('below_floor_fraction'))} \\\\"
        )
    lines.extend(CHAIN_TABLE_CLOSE)
    return "\n".join(lines) + "\n"


def triples_float(
    data: dict[str, Any], depth: int = 3, cis: dict[str, Any] | None = None
) -> str:
    row_name = data["row"]
    cis = cis or {}
    chains = [entry for entry in data["chains"] if entry["strategy"].count("+") + 1 == depth]
    chains.sort(key=lambda entry: -float(entry["removal"]))
    prompts = int(data.get("n_prompts") or 0)
    lines = [
        *CHAIN_TABLE_OPEN,
        rf"\caption{{Best ordered triples on the held-out split ({row_name.upper()}). "
        rf"{int(data.get('n_documents', 0))} documents, {prompts} prompts. Intervals are "
        r"prompt-clustered $95\%$ bootstrap. The third step is compared against the pair "
        r"it extends.}",
        r"\label{tab:triples-" + row_name + "}",
        *CHAIN_TABLE_START,
        chain_header(),
        r"\midrule",
    ]
    if chains:
        for rank, entry in enumerate(chains, start=1):
            chain_ci = cis.get(entry["strategy"], {})
            lines.append(
                f"{rank} & {latex_escape(chain_display(entry['strategy']))} & "
                f"{run(entry['removal'])} {pm(*chain_ci.get('removal', (None, None)))} & "
                f"{run(entry.get('S'))} {pm(*chain_ci.get('S', (None, None)))} & "
                f"{run(entry.get('tpr_at_fpr'))} & {run(entry.get('length_ratio'))} & "
                f"{run(entry.get('below_floor_fraction'))} \\\\"
            )
    else:
        lines.append(
            r"\multicolumn{6}{l}{No depth-3 chain entered the shortlist.} \\\\"
        )
    lines.extend(CHAIN_TABLE_CLOSE)
    return "\n".join(lines) + "\n"


def length_float(data: dict[str, Any]) -> str:
    row_name = data["row"]
    lines = [
        r"\begin{table}[t]",
        r"\centering",
        r"\small",
        rf"\caption{{Removal and preservation by length bucket for the recommended "
        rf"chain on {row_name.upper()}. TPR at a $1\%$ false-positive rate comes from "
        r"the parametric null.}",
        r"\label{tab:length-" + row_name + "}",
        r"\begin{tabular}{@{}lcccc@{}}",
        r"\toprule",
        r"Bucket (tokens) & Documents & Removal $\uparrow$ & TPR@1\%FPR $\downarrow$ & COMET $\uparrow$ \\",  # noqa: E501
        r"\midrule",
    ]
    for entry in data["length"]:
        lines.append(
            f"{latex_escape(entry['bucket'])} & {int(entry.get('n', 0))} & "
            f"{run(entry.get('removal'))} & {run(entry.get('tpr_at_fpr'))} & "
            f"{run(entry.get('comet'))} \\\\"
        )
    lines.extend([r"\bottomrule", r"\end{tabular}", r"\end{table}"])
    return "\n".join(lines) + "\n"


def tau_float(data: dict[str, Any]) -> str:
    row_name = data["row"]
    labels = {
        round(data["tau"] - 0.05, 4): r"$\tau - 0.05$",
        round(data["tau"], 4): r"$\tau$",
        round(data["tau"] + 0.05, 4): r"$\tau + 0.05$",
    }
    lines = [
        r"\begin{table}[t]",
        r"\centering",
        r"\small",
        rf"\caption{{Recommended chain at three semantic floors on {row_name.upper()}. "
        r"The chain is selected on the search split at each floor, with the same "
        r"$0.02$ tolerance, and the removal and COMET columns are held-out values.}",
        r"\label{tab:tau-" + row_name + "}",
        r"\begin{tabular}{@{}lccc@{}}",
        r"\toprule",
        r"Floor & Recommended chain & Removal $\uparrow$ & COMET $\uparrow$ \\",
        r"\midrule",
    ]
    for entry in data["tau_sensitivity"]:
        label = labels.get(round(float(entry["tau"]), 4), f"{entry['tau']:.2f}")
        lines.append(
            f"{label} & {latex_escape(chain_display(entry['chain']))} & "
            f"{run(entry.get('removal'))} & {run(entry.get('comet'))} \\\\"
        )
    lines.extend([r"\bottomrule", r"\end{tabular}", r"\end{table}"])
    return "\n".join(lines) + "\n"


def perdomain_float(data: dict[str, Any]) -> str:
    row_name = data["row"]
    lines = [
        r"\begin{table}[t]",
        r"\centering",
        r"\small",
        rf"\caption{{Recommended chain per domain on held-out documents ({row_name.upper()}), "
        r"with the search-split chain fixed at $\tau$.}",
        r"\label{tab:perdomain-" + row_name + "}",
        r"\begin{tabular}{@{}llcc@{}}",
        r"\toprule",
        r"Domain & Recommended chain & Removal $\uparrow$ & COMET $\uparrow$ \\",
        r"\midrule",
    ]
    for entry in data["domains"]:
        domain = DOMAIN_NAMES.get(str(entry["domain"]), str(entry["domain"]))
        lines.append(
            f"{latex_escape(domain)} & {latex_escape(chain_display(entry['chain']))} & "
            f"{run(entry.get('removal'))} & {run(entry.get('comet'))} \\\\"
        )
    lines.extend([r"\bottomrule", r"\end{tabular}", r"\end{table}"])
    return "\n".join(lines) + "\n"


def singles_float(rows: list[dict[str, Any]], row_name: str) -> str:
    documents = int(rows[0].get("n_documents", 0)) if rows else 0
    prompts = int(rows[0].get("n_prompts", 0)) if rows else 0
    lines = [
        r"\begin{table}[t]",
        r"\centering",
        r"\small",
        rf"\caption{{Single tactics at their operating intensity on the search subset "
        rf"({row_name.upper()}), {documents} documents, {prompts} prompts. Removal is the "
        r"fraction of documents whose mark is removed at $\alpha = 0.05$, and the interval "
        r"is Wilson on the document count. $S$ is the unweighted mean of BERTScore-F1 and "
        r"COMET. Failed docs counts documents the attacker or detector could not score.}",
        r"\label{tab:singles-" + row_name + "}",
        r"\setlength{\tabcolsep}{4pt}",
        r"\begin{tabular}{@{}>{\raggedright\arraybackslash}p{4.2cm}cccc@{}}",
        r"\toprule",
        r"Tactic & Removal $\uparrow$ & 95\% CI & $S$ $\uparrow$ & Failed docs \\",
        r"\midrule",
    ]
    for row in rows:
        n = int(row.get("n_documents", 0))
        low, high = wilson(float(row["removal"]) * n, n) if n else (None, None)
        lines.append(
            f"{latex_escape(display_name(row['tactic']))} & "
            f"{row['removal']:.3f} & {interval(low, high)} & "
            f"{row['preservation']:.3f} & {format_failed(row)} \\\\"
        )
    lines.extend([r"\bottomrule", r"\end{tabular}", r"\end{table}"])
    return "\n".join(lines) + "\n"


def intensity_float(rows: list[dict[str, Any]], control: dict[str, Any], row_name: str) -> str:
    lines = [
        r"\begin{table}[t]",
        r"\centering",
        r"\small",
        rf"\caption{{Depth-1 intensity sweep ({row_name.upper()}). Rows are grouped "
        r"by tactic and sorted by intensity within each group; the Unicode scrub is "
        r"the control and is separated at the foot. Removal is the fraction of "
        r"documents whose mark is removed at $\alpha = 0.05$. $S$ is the unweighted "
        r"mean of BERTScore-F1 and COMET. A dash marks a quantity the run did not "
        r"record.}",
        r"\label{tab:intensity-" + row_name + "}",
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
                "n_documents": indexed[(tactic, level)].get("n_documents"),
                "n_prompts": indexed[(tactic, level)].get("n_prompts"),
            }
        )

    sweep.sort(key=lambda row: (display_name(row["tactic"]), row["intensity"]))

    out_dir.mkdir(parents=True, exist_ok=True)
    singles_out = out_dir / f"singles-{args.row}.tex"
    intensity_out = out_dir / f"intensity-{args.row}.tex"
    singles_out.write_text(singles_float(selected, args.row), encoding="utf-8")
    intensity_out.write_text(intensity_float(sweep, control, args.row), encoding="utf-8")

    written = [
        f"{singles_out}: {len(selected)} tactic rows",
        f"{intensity_out}: {len(sweep)} sweep rows plus control",
    ]
    breakdown_path = Path(args.breakdown or f"results/breakdown-{args.row}.json")
    cis = prompt_intervals(Path(f"results/perdoc-holdout-{args.row}.jsonl"))
    if breakdown_path.exists():
        data = json.loads(breakdown_path.read_text(encoding="utf-8"))
        builders = {
            "length": lambda d: length_float(d),
            "tau": lambda d: tau_float(d),
            "perdomain": lambda d: perdomain_float(d),
            "pairs": lambda d: pairs_float(d, 2, cis),
            "triples": lambda d: triples_float(d, 3, cis),
        }
        for name, builder in builders.items():
            target = out_dir / f"{name}-{args.row}.tex"
            target.write_text(builder(data), encoding="utf-8")
            written.append(str(target))
    print("; ".join(written))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
