#!/usr/bin/env python3
"""Turn the three transfer arm measurements into a report and a LaTeX table.

Usage:
    python scripts/build_transfer_report.py
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from efface.config import load  # noqa: E402
from efface.evaluate.stats import holm, wilson_interval  # noqa: E402
from efface.evaluate.transfer import (  # noqa: E402
    mcnemar_exact,
    normalised_removal,
    paired_delta,
    spearman,
)
from efface.watermark import read_jsonl  # noqa: E402

SCHEME_LABEL = {
    "synthid": "SynthID-Text",
    "vllm_gumbel": "vLLM Gumbel",
    "mistral_keyrings": "Mistral Keyrings",
}
def normalise_slug(text: str) -> str:
    """One canonical slug: plus signs between steps, no trailing zeros.

    The config writes ``a@1.0,b@0.5``. The records write ``a@1+b@0.5``.
    Both normalise to ``a@1+b@0.5``.
    """
    parts = []
    for item in text.replace(",", "+").split("+"):
        tactic, _, level = item.partition("@")
        parts.append(f"{tactic}@{float(level):g}" if level else tactic)
    return "+".join(parts)


CELL_LABEL = {
    normalise_slug(key): label
    for key, label in {
        "unicode_scrub@1.0": "Control",
        "instruction_paraphrase@1.0": "Best single",
        "crosslingual_generation@1.0+document_rewrite@0.5": "Best pair",
        "crosslingual_generation@1.0+discourse_paraphrase@1.0"
        "+synonym_substitution@0.4": "Best triple",
    }.items()
}
ARM_PREFIX = {
    "synthid": "Synthid",
    "vllm_gumbel": "Vllm",
    "mistral_keyrings": "Mistral",
}
SPEARMAN_MACRO = {
    "vllm_gumbel": "TransferVllmSpearman",
    "mistral_keyrings": "TransferMistralSpearman",
}
SINGLE_PAIR_MACRO = {
    "synthid": "TransferSynthidSinglePairP",
    "vllm_gumbel": "TransferVllmSinglePairP",
    "mistral_keyrings": "TransferMistralSinglePairP",
}
PAIR_CHAIN_MACRO = {
    "synthid": "TransferSynthidPairChainP",
    "vllm_gumbel": "TransferVllmPairChainP",
    "mistral_keyrings": "TransferMistralPairChainP",
}
SINGLE_PAIR_HOLM_MACRO = {
    "synthid": "TransferSynthidSinglePairHolm",
    "vllm_gumbel": "TransferVllmSinglePairHolm",
    "mistral_keyrings": "TransferMistralSinglePairHolm",
}


def format_p(value: float) -> str:
    """A p-value for prose, with a floor for very small values."""
    if value < 0.001:
        return "$p < 0.001$"
    return f"$p = {value:.3f}$"


def cell_label(slug: str) -> str:
    return CELL_LABEL[normalise_slug(slug)]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/transfer.yaml")
    parser.add_argument("--out", default="results/transfer/report.json")
    parser.add_argument("--latex", default="paper/tables/transfer.tex")
    return parser.parse_args()


def slug_of(entry: dict) -> str:
    return normalise_slug(
        "+".join(f"{step['tactic']}@{step['intensity']}" for step in entry["strategy"])
    )


def load_documents(path: Path) -> dict[str, list[tuple[str, bool]]]:
    """One pass over documents.jsonl, grouped by strategy slug."""
    grouped: dict[str, list[tuple[str, bool]]] = {}
    if not path.exists():
        return grouped
    for row in read_jsonl(path):
        grouped.setdefault(normalise_slug(str(row["strategy"])), []).append(
            (str(row["prompt_id"]), bool(row["removed"]))
        )
    return grouped


def load_flags(path: Path) -> dict[str, dict[str, bool]]:
    """Removal flags keyed by strategy slug and document id."""
    flags: dict[str, dict[str, bool]] = {}
    if not path.exists():
        return flags
    for row in read_jsonl(path):
        slug = normalise_slug(str(row["strategy"]))
        flags.setdefault(slug, {})[str(row["doc_id"])] = bool(row["removed"])
    return flags


def load_arm(directory: Path) -> dict[str, dict]:
    documents = load_documents(directory / "documents.jsonl")
    cells: dict[str, dict] = {}
    for entry in read_jsonl(directory / "measurements.jsonl"):
        slug = slug_of(entry)
        rows = documents.get(slug, [])
        success = sum(1 for _, removed in rows if removed)
        total = len(rows)
        if total == 0:
            # A measurement without per-document rows still has an exact
            # document mean. Rebuild the counts from the row itself.
            scored = int(entry["n_documents"]) - int(entry.get("failed_documents", 0))
            scored = max(0, scored)
            success = round(float(entry["removal"]) * scored)
            total = scored
        low, high = wilson_interval(success, total) if total else (0.0, 0.0)
        cells[slug] = {
            "removal": float(entry["removal"]),
            "preservation": float(entry["preservation"]),
            "n_documents": int(entry["n_documents"]),
            "failed_documents": int(entry.get("failed_documents", 0)),
            "removed": success,
            "scored": total,
            "wilson_low": low,
            "wilson_high": high,
            "documents": rows,
        }
    return cells


def main() -> int:
    args = parse_args()
    config = load(args.config)
    cells = [normalise_slug(slug) for slug in config["cells"]]
    order = [cell_label(slug) for slug in cells]

    arms: dict[str, dict[str, dict]] = {}
    flags: dict[str, dict[str, dict[str, bool]]] = {}
    for name in config["arms"]:
        directory = Path("results/transfer") / name
        if not (directory / "measurements.jsonl").exists():
            raise SystemExit(f"{directory}/measurements.jsonl is missing")
        arms[name] = load_arm(directory)
        flags[name] = load_flags(directory / "documents.jsonl")

    if config["arms"]:
        arms.setdefault("synthid", {})
    reference = arms.get("synthid", {})
    reference_vector = [reference[slug]["removal"] for slug in cells[1:]] if reference else []

    report: dict = {
        "config": args.config,
        "cells": [cell_label(slug) for slug in cells],
        "arms": {},
        "comparisons": {},
    }
    for name, table in arms.items():
        block = {
            "scheme": SCHEME_LABEL[name],
            "cells": {
                cell_label(slug): {
                    key: value
                    for key, value in table[slug].items()
                    if key != "documents"
                }
                for slug in cells
                if slug in table
            },
        }
        control = table.get(cells[0])
        if control:
            block["normalised_removal"] = {
                cell_label(slug): normalised_removal(
                    control=control["removal"], observed=table[slug]["removal"]
                )
                for slug in cells[1:]
                if slug in table
            }
        if name != "synthid" and reference_vector:
            vector = [table[slug]["removal"] for slug in cells[1:]]
            block["spearman_vs_synthid"] = spearman(reference_vector, vector)
            block["paired_vs_synthid"] = {
                cell_label(slug): dict(
                    zip(
                        ("delta", "low", "high"),
                        paired_delta(
                            table[slug]["documents"],
                            reference[slug]["documents"],
                        ),
                        strict=True,
                    )
                )
                for slug in cells
                if slug in table and slug in reference and table[slug]["documents"]
            }
        single, pair, chain = cells[1], cells[2], cells[3]
        arm_flags = flags.get(name, {})
        for field, left, right in (
            ("single_pair_mcnemar", single, pair),
            ("pair_chain_mcnemar", pair, chain),
        ):
            if left not in arm_flags or right not in arm_flags:
                continue
            shared_documents = sorted(set(arm_flags[left]) & set(arm_flags[right]))
            if not shared_documents:
                continue
            block[field] = mcnemar_exact(
                [
                    (arm_flags[left][doc], arm_flags[right][doc])
                    for doc in shared_documents
                ]
            )
        report["arms"][name] = block

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    macros = {}
    for name, table in arms.items():
        prefix = ARM_PREFIX[name]
        for slug, short in (
            (cells[0], "Control"),
            (cells[1], "Single"),
            (cells[2], "Pair"),
            (cells[-1], "Chain"),
        ):
            cell = table.get(slug)
            if cell is None:
                continue
            macros[f"Transfer{prefix}{short}"] = f"{cell['removal']:.3f}"
            macros[f"Transfer{prefix}{short}S"] = f"{cell['preservation']:.3f}"
    adjusted: dict[str, float] = {}
    tested = {
        name: block["single_pair_mcnemar"]
        for name, block in report["arms"].items()
        if "single_pair_mcnemar" in block
    }
    if tested:
        names = sorted(tested)
        for name, value in zip(names, holm([tested[name] for name in names]), strict=True):
            adjusted[name] = value
    for name, block in report["arms"].items():
        if "spearman_vs_synthid" in block:
            macros[SPEARMAN_MACRO[name]] = f"{block['spearman_vs_synthid']:.2f}"
        if "single_pair_mcnemar" in block:
            macros[SINGLE_PAIR_MACRO[name]] = format_p(block["single_pair_mcnemar"])
            macros[SINGLE_PAIR_HOLM_MACRO[name]] = format_p(adjusted[name])
        if "pair_chain_mcnemar" in block:
            macros[PAIR_CHAIN_MACRO[name]] = format_p(block["pair_chain_mcnemar"])
    # The macros must live outside the float: \newcommand inside an
    # environment is local to it, so the body text would not see them.
    lines = [f"\\newcommand{{\\{macro}}}{{{value}}}" for macro, value in sorted(macros.items())]
    lines += [
        "\\begin{table}[t]",
        "\\centering",
        "\\small",
        "\\caption{Transfer of the four selected cells across three schemes, on",
        "prompts from the search split, 240 documents per cell where the length",
        "guard and the detector allow it. Removal is the fraction of documents",
        "whose mark is not detected at the arm's own operating point. The control",
        "is a Unicode scrub, so its removal is the share of unedited watermarked",
        "documents that the detector already misses. $S$ is the preservation",
        "composite. Intervals are Wilson 95\\%.}",
        "\\label{tab:transfer}",
    ]
    lines += [
        "\\setlength{\\tabcolsep}{4pt}",
        "\\begin{tabular}{@{}>{\\raggedright\\arraybackslash}p{3.0cm}ccccc@{}}",
        "\\toprule",
        "Cell & Removal & 95\\% CI & $S$ & Failed \\\\",
        "\\midrule",
    ]
    for index, (_, block) in enumerate(report["arms"].items()):
        if index:
            lines.append("\\addlinespace")
        lines.append(f"\\multicolumn{{5}}{{@{{}}l}}{{\\textit{{{block['scheme']}}}}} \\\\")
        for label in order:
            cell = block["cells"].get(label)
            if cell is None:
                continue
            low, high = cell["wilson_low"], cell["wilson_high"]
            lines.append(
                f"{label} & {cell['removal']:.3f} & "
                f"{low:.3f}--{high:.3f} & {cell['preservation']:.3f} & "
                f"{cell['failed_documents']} \\\\"
            )
    lines += ["\\bottomrule", "\\end{tabular}", "\\end{table}", ""]
    latex = Path(args.latex)
    latex.parent.mkdir(parents=True, exist_ok=True)
    latex.write_text("\n".join(lines), encoding="utf-8")

    print(f"wrote {out}")
    print(f"wrote {latex}")
    for _, block in report["arms"].items():
        rate = block["cells"].get("Best triple", {}).get("removal")
        rho = block.get("spearman_vs_synthid")
        extra = "" if rho is None else f", rho={rho:.2f}"
        shown = "n/a" if rate is None else f"{rate:.3f}"
        print(f"{block['scheme']:18s} best triple {shown}{extra}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
