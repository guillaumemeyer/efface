#!/usr/bin/env python3
"""Plot removal and preservation across chain depth for each scheme (W4.2).

Two panels share the cell axis: control, best single, best pair, best triple.
The left panel is removal with Wilson 95% intervals. The right panel is the
preservation composite with the semantic floor. One line per scheme, so the
figure shows the claim the text makes: the cell order transfers, the level
does not.

Usage:
    python scripts/plot_transfer.py --report results/transfer/report.json \\
        --out paper/figures/transfer.pdf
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

# Okabe and Ito (2008) palette, as in plot_frontier.py.
ARM_STYLE: dict[str, dict[str, Any]] = {
    "synthid": {"color": "#0072B2", "marker": "o", "label": "SynthID-Text"},
    "vllm_gumbel": {"color": "#E69F00", "marker": "s", "label": "vLLM Gumbel"},
    "mistral_keyrings": {"color": "#D55E00", "marker": "D", "label": "Mistral Keyrings"},
}

CELL_LABELS = {
    "Control": "control",
    "Best single": "single",
    "Best pair": "pair",
    "Best triple": "triple",
}


def load_arms(report: Path) -> tuple[list[str], dict[str, dict[str, Any]]]:
    data = json.loads(report.read_text(encoding="utf-8"))
    cells = [cell for cell in data["cells"] if cell in CELL_LABELS]
    arms = {name: data["arms"][name] for name in ARM_STYLE if name in data["arms"]}
    if not arms:
        raise SystemExit(f"no known arm in {report}")
    return cells, arms


def style() -> None:
    plt.rcParams.update(
        {
            "font.family": "serif",
            "font.serif": ["DejaVu Serif"],
            "mathtext.fontset": "dejavuserif",
            "font.size": 8.5,
            "axes.labelsize": 8.5,
            "xtick.labelsize": 8,
            "ytick.labelsize": 8,
            "legend.fontsize": 7,
            "axes.linewidth": 0.7,
            "xtick.major.width": 0.6,
            "ytick.major.width": 0.6,
            "pdf.fonttype": 42,
        }
    )


def plot(cells: list[str], arms: dict[str, dict[str, Any]], *, tau: float, out: Path) -> None:
    style()
    fig, (left, right) = plt.subplots(1, 2, figsize=(6.5, 2.75), sharex=True)
    fig.subplots_adjust(left=0.075, right=0.985, top=0.86, bottom=0.30, wspace=0.26)

    x = list(range(len(cells)))
    for name, arm in arms.items():
        look = ARM_STYLE[name]
        rows = [arm["cells"][cell] for cell in cells]
        removal = [float(row["removal"]) for row in rows]
        low = [float(row.get("wilson_low", row["removal"])) for row in rows]
        high = [float(row.get("wilson_high", row["removal"])) for row in rows]
        preservation = [float(row["preservation"]) for row in rows]

        lower = [max(0.0, value - bound) for value, bound in zip(removal, low, strict=True)]
        upper = [max(0.0, bound - value) for value, bound in zip(removal, high, strict=True)]
        left.errorbar(
            x,
            removal,
            yerr=[lower, upper],
            color=look["color"],
            marker=look["marker"],
            markersize=4.5,
            linewidth=1.1,
            elinewidth=0.8,
            capsize=2.0,
            label=look["label"],
            zorder=3,
        )
        right.plot(
            x,
            preservation,
            color=look["color"],
            marker=look["marker"],
            markersize=4.5,
            linewidth=1.1,
            zorder=3,
        )

    for ax in (left, right):
        ax.grid(axis="y", color="#e6e6e6", linewidth=0.5, zorder=0)
        ax.set_axisbelow(True)
        ax.set_xticks(x)
        ax.set_xticklabels([CELL_LABELS[cell] for cell in cells])
        ax.set_xlim(-0.25, len(cells) - 0.75)

    left.set_ylabel("Removal rate")
    left.set_ylim(0.0, 1.02)
    left.yaxis.set_major_locator(MultipleLocator(0.2))

    right.set_ylabel(r"Preservation $S$")
    right.set_ylim(0.78, 1.0)
    right.yaxis.set_major_locator(MultipleLocator(0.05))
    right.axhline(tau, color="#444444", linewidth=0.9, zorder=1)

    for ax, letter in ((left, "a"), (right, "b")):
        ax.set_title(f"({letter})", loc="left", pad=4, fontsize=9)

    handles = [
        Line2D(
            [],
            [],
            color=ARM_STYLE[name]["color"],
            marker=ARM_STYLE[name]["marker"],
            markersize=4.5,
            linewidth=1.1,
            label=ARM_STYLE[name]["label"],
        )
        for name in arms
    ]
    handles.append(
        Line2D([], [], color="#444444", linewidth=0.9, label=rf"floor $\tau={tau:.2f}$")
    )
    fig.legend(
        handles=handles,
        loc="lower center",
        bbox_to_anchor=(0.5, 0.005),
        ncol=4,
        frameon=False,
        handletextpad=0.5,
        columnspacing=1.6,
        labelspacing=0.4,
    )

    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, format="pdf")
    plt.close(fig)
    print(f"wrote {out}: {len(arms)} arms, {len(cells)} cells")


def main() -> int:
    parser = argparse.ArgumentParser(description="Plot transfer across chain depth.")
    parser.add_argument("--report", default="results/transfer/report.json")
    parser.add_argument("--out", default="paper/figures/transfer.pdf")
    parser.add_argument("--tau", type=float, default=0.80)
    args = parser.parse_args()

    cells, arms = load_arms(Path(args.report))
    plot(cells, arms, tau=args.tau, out=Path(args.out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
