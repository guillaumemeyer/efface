#!/usr/bin/env python3
"""Plot the second-attacker ablation as a dumbbell chart (W3.10).

Each row is one chain. The line joins removal under the search attacker (Qwen)
to removal under the second attacker (Mistral), so the length of the line is
the delta the table reports. One panel per generator row, with Spearman's rho
in the panel title.

Usage:
    python scripts/plot_ablation.py --out paper/figures/ablation.pdf
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import MultipleLocator

QWEN_COLOR = "#0072B2"
MISTRAL_COLOR = "#D55E00"

SHORT = {
    "instruction_paraphrase": "instr. paraphrase",
    "discourse_paraphrase": "discourse paraphr.",
    "mlm_infill": "MLM",
    "style_normalisation": "style norm.",
    "document_rewrite": "doc. rewrite",
    "backtranslate_single": "single-pivot BT",
    "backtranslate_multi": "multi-hop BT",
    "crosslingual_generation": "cross-lingual",
    "synonym_substitution": "synonym",
    "regeneration": "regeneration",
    "unicode_scrub": "Unicode scrub",
}


def label(slug: str) -> str:
    parts = []
    for step in slug.split("+"):
        tactic, _, level = step.partition("@")
        text = SHORT.get(tactic, tactic.replace("_", " "))
        if level and abs(float(level) - 1.0) > 1e-9:
            text = f"{text} {float(level):g}"
        parts.append(text)
    return " + ".join(parts)


def load(row: str, folder: Path) -> dict[str, Any]:
    path = folder / f"ablation-{row}.json"
    if not path.exists():
        raise SystemExit(f"missing {path}: run scripts/build_ablation.py --row {row}")
    return json.loads(path.read_text(encoding="utf-8"))


def style() -> None:
    plt.rcParams.update(
        {
            "font.family": "serif",
            "font.serif": ["DejaVu Serif"],
            "mathtext.fontset": "dejavuserif",
            "font.size": 8,
            "axes.labelsize": 8,
            "xtick.labelsize": 7.5,
            "ytick.labelsize": 7,
            "legend.fontsize": 7,
            "axes.linewidth": 0.7,
            "xtick.major.width": 0.6,
            "ytick.major.width": 0.6,
            "pdf.fonttype": 42,
        }
    )


def plot(reports: dict[str, dict[str, Any]], *, out: Path) -> None:
    style()
    rows = reports["g1"]["rows"]
    count = len(rows)
    fig, axes = plt.subplots(1, 2, figsize=(6.5, 3.3), sharey=True)
    fig.subplots_adjust(left=0.175, right=0.988, top=0.86, bottom=0.21, wspace=0.08)

    y = list(range(count))[::-1]
    for ax, (row, report) in zip(axes, reports.items(), strict=True):
        data = report["rows"]
        for position, entry in zip(y, data, strict=True):
            qwen = float(entry["qwen_removal"])
            mistral = float(entry["mistral_removal"])
            ax.plot([qwen, mistral], [position, position], color="#bbbbbb", linewidth=1.6, zorder=1)
            ax.scatter([qwen], [position], s=26, color=QWEN_COLOR, marker="o", zorder=3)
            ax.scatter([mistral], [position], s=26, color=MISTRAL_COLOR, marker="s", zorder=3)
            ax.text(
                max(qwen, mistral) + 0.02,
                position,
                f"{mistral - qwen:+.3f}",
                va="center",
                ha="left",
                fontsize=6.5,
                color="#444444",
            )
        ax.set_xlim(0.0, 1.12)
        ax.set_ylim(-0.7, count - 0.3)
        ax.xaxis.set_major_locator(MultipleLocator(0.25))
        ax.grid(axis="x", color="#e6e6e6", linewidth=0.5, zorder=0)
        ax.set_axisbelow(True)
        ax.set_title(
            f"({chr(97 + list(reports).index(row))}) {row.upper()}, "
            rf"$\rho={report['spearman_rho']:.2f}$",
            loc="left",
            pad=4,
            fontsize=8.5,
        )
        ax.set_yticks(y)
        ax.set_yticklabels(
            [label(entry["strategy"]).replace(" + ", "\n+ ") for entry in data],
            fontsize=6.2,
            linespacing=0.95,
        )

    fig.supxlabel("Removal rate", y=0.055, fontsize=8)

    handles = [
        Line2D([], [], marker="o", linestyle="", color=QWEN_COLOR, markersize=5,
               label="Qwen"),
        Line2D([], [], marker="s", linestyle="", color=MISTRAL_COLOR, markersize=5,
               label="Mistral"),
    ]
    fig.legend(
        handles=handles,
        loc="lower center",
        bbox_to_anchor=(0.5, 0.0),
        ncol=2,
        frameon=False,
        handletextpad=0.4,
        columnspacing=1.4,
    )

    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, format="pdf")
    plt.close(fig)
    print(f"wrote {out}: {count} chains, rows {', '.join(reports)}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Plot the second-attacker ablation.")
    parser.add_argument("--rows", nargs="+", default=["g1", "g2"])
    parser.add_argument("--results", default="results")
    parser.add_argument("--out", default="paper/figures/ablation.pdf")
    args = parser.parse_args()

    folder = Path(args.results)
    reports = {row: load(row, folder) for row in args.rows}
    plot(reports, out=Path(args.out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
