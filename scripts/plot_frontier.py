#!/usr/bin/env python3
"""Plot the removal-preservation frontier for one search row (W4.2).

Removal is on the vertical axis and preservation ``S`` on the horizontal axis.
Marker colour and shape encode the tactic family; fill encodes the semantic
floor, so filled rows meet it and hollow rows fall below it. Every point comes
from the measurement JSONL, so the figure never shows a strategy that was not
measured.

The figure is drawn at the text width of the single-column paper (6.5 in) with
8 pt labels, so ``\\includegraphics[width=\\linewidth]`` places it without
scaling.

Usage:
    python scripts/plot_frontier.py --row g1 --out paper/figures/frontier.pdf
"""

from __future__ import annotations

import argparse
import json
import textwrap
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import FormatStrFormatter, MultipleLocator
from matplotlib.transforms import Bbox

from efface.search.config import FAMILIES

# Okabe and Ito (2008) palette, distinguishable under the common colour-vision
# deficiencies.
FAMILY_STYLE: dict[str, dict[str, str]] = {
    "paraphrase": {"color": "#0072B2", "marker": "o", "name": "paraphrase"},
    "back_translation": {"color": "#E69F00", "marker": "s", "name": "back-translation"},
    "token_edits": {"color": "#009E73", "marker": "^", "name": "token edits"},
    "regeneration": {"color": "#D55E00", "marker": "D", "name": "regeneration"},
    "control": {"color": "#555555", "marker": "X", "name": "control"},
    "other": {"color": "#777777", "marker": "o", "name": "other"},
}

# Display names match the tactics table in paper section 7.
TACTIC_NAMES: dict[str, str] = {
    "instruction_paraphrase": "instruction paraphrase",
    "discourse_paraphrase": "discourse paraphrase",
    "mlm_infill": "masked-LM infill",
    "style_normalisation": "style normalisation",
    "document_rewrite": "document rewrite",
    "backtranslate_single": "single-pivot back-translation",
    "backtranslate_multi": "multi-hop back-translation",
    "crosslingual_generation": "cross-lingual generation",
    "synonym_substitution": "synonym substitution",
    "random_edits": "random word edits",
    "typo_noise": "typo noise",
    "regeneration": "non-origin regeneration",
    "unicode_scrub": "Unicode scrub",
}

# The figure has no room for the full names: a three-tactic chain in full is
# about sixty characters wide and two of them cannot share a row. The labels
# use these short forms, and the caption spells them out.
SHORT_NAMES: dict[str, str] = {
    "instruction_paraphrase": "instr. para.",
    "discourse_paraphrase": "discourse para.",
    "mlm_infill": "MLM infill",
    "style_normalisation": "style norm.",
    "document_rewrite": "doc. rewrite",
    "backtranslate_single": "single-pivot BT",
    "backtranslate_multi": "multi-hop BT",
    "crosslingual_generation": "cross-lingual gen.",
    "synonym_substitution": "syn. sub.",
    "random_edits": "random edits",
    "typo_noise": "typo noise",
    "regeneration": "regeneration",
    "unicode_scrub": "control",
}

CONTROL_TACTIC = "unicode_scrub"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--measurements", default=None)
    parser.add_argument("--row", default="g1")
    parser.add_argument("--out", default="paper/figures/frontier.pdf")
    parser.add_argument("--tau", type=float, default=0.80)
    # One label fits the panel. The top-removal chains sit in the densest part
    # of the cloud, so more labels than that collide even with the grid search.
    parser.add_argument("--labels", type=int, default=1)
    return parser.parse_args()


def intensity_text(value: float) -> str:
    return f"{value:.1f}" if float(value).is_integer() else f"{value:g}"


def family_of(tactic: str) -> str:
    if tactic == CONTROL_TACTIC:
        return "control"
    return FAMILIES.get(tactic, "other")


def strategy_label(strategy: list[dict[str, Any]]) -> str:
    parts = []
    for step in strategy:
        tactic = step["tactic"]
        name = SHORT_NAMES.get(tactic, TACTIC_NAMES.get(tactic, tactic.replace("_", " ")))
        intensity = float(step["intensity"])
        if abs(intensity - 1.0) > 1e-9:
            name = f"{name} {intensity_text(intensity)}"
        parts.append(name)
    return textwrap.fill(" + ".join(parts), width=22)


def load_measurements(path: Path) -> list[dict[str, Any]]:
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        record = json.loads(line)
        strategy = record["strategy"]
        rows.append(
            {
                "label": strategy_label(strategy),
                "family": family_of(strategy[-1]["tactic"]),
                "depth": len(strategy),
                "removal": float(record["removal"]),
                "preservation": float(record["preservation"]),
            }
        )
    if not rows:
        raise SystemExit(f"no measurements in {path}")
    return rows


def distance_to_segment(
    px: float, py: float, ax0: float, ay0: float, bx0: float, by0: float
) -> float:
    dx, dy = bx0 - ax0, by0 - ay0
    if dx == 0.0 and dy == 0.0:
        return ((px - ax0) ** 2 + (py - ay0) ** 2) ** 0.5
    t = max(0.0, min(1.0, ((px - ax0) * dx + (py - ay0) * dy) / (dx * dx + dy * dy)))
    return ((px - (ax0 + t * dx)) ** 2 + (py - (ay0 + t * dy)) ** 2) ** 0.5


def place_labels(
    fig: plt.Figure,
    ax: plt.Axes,
    rows: list[dict[str, Any]],
    count: int,
    reserved: list[Any],
) -> int:
    """Label the highest-removal rows without covering other points or labels.

    Returns the number of overlapping pairs it left behind, so the caller can
    fail a build instead of shipping a figure with two labels on top of each
    other.
    """
    if count <= 0:
        return 0
    labelled = sorted(rows, key=lambda row: row["removal"], reverse=True)[:count]
    renderer = fig.canvas.get_renderer()
    axes_bbox = ax.get_window_extent()
    point_xy = ax.transData.transform([(row["preservation"], row["removal"]) for row in rows])
    point_xy_list = [(float(px), float(py)) for px, py in point_xy]
    placed: list[Any] = list(reserved)

    # The top-removal chains sit in the densest part of the cloud, so a label
    # beside its own point covers several others. Candidates are grid positions
    # over the whole panel, and the score prefers a free spot near the point.
    xs = [0.02 + 0.055 * step for step in range(16)]
    ys = [0.03 + 0.07 * step for step in range(13)]

    def make(row: dict[str, Any], fx: float, fy: float) -> Any:
        return ax.annotate(
            row["label"],
            xy=(row["preservation"], row["removal"]),
            xytext=(fx, fy),
            textcoords="axes fraction",
            ha="left",
            va="bottom",
            fontsize=7.5,
            color="#222222",
            zorder=7,
            bbox=dict(boxstyle="round,pad=0.18", facecolor="white", edgecolor="none", alpha=0.9),
            arrowprops=dict(arrowstyle="-", color="#666666", lw=0.45, shrinkA=3, shrinkB=2.5),
        )

    for row in labelled:
        probe = make(row, 0.5, 0.5)
        fig.canvas.draw()
        extent = probe.get_window_extent(renderer)
        width, height = float(extent.width), float(extent.height)
        probe.remove()
        own = ax.transData.transform((row["preservation"], row["removal"]))
        own_x, own_y = float(own[0]), float(own[1])
        best: tuple[float, float] | None = None
        best_cost = float("inf")
        for fx in xs:
            for fy in ys:
                corner = ax.transAxes.transform((fx, fy))
                x0, y0 = float(corner[0]), float(corner[1])
                if x0 + width > axes_bbox.x1 or y0 + height > axes_bbox.y1:
                    continue
                rect = Bbox.from_bounds(x0, y0, width, height)
                point_hits = sum(
                    rect.contains(px, py)
                    for _other, (px, py) in zip(rows, point_xy_list, strict=False)
                )
                label_hits = sum(rect.overlaps(other) for other in placed)
                gap = ((x0 - own_x) ** 2 + (y0 - own_y) ** 2) ** 0.5
                # A label on top of another label is the failure this function
                # exists to prevent, so it outweighs covering a marker.
                cost = 10_000.0 * label_hits + 100.0 * point_hits + gap
                if cost < best_cost:
                    best_cost = cost
                    best = (fx, fy)
        if best is None:
            continue
        annotation = make(row, *best)
        fig.canvas.draw()
        placed.append(annotation.get_window_extent(renderer))

    overlaps = 0
    for index, first in enumerate(placed):
        for second in placed[index + 1 :]:
            if first.overlaps(second):
                overlaps += 1
    return overlaps


def plot(rows: list[dict[str, Any]], *, row_name: str, tau: float, labels: int, out: Path) -> None:
    plt.rcParams.update(
        {
            "font.family": "serif",
            "font.serif": ["DejaVu Serif"],
            "mathtext.fontset": "dejavuserif",
            "font.size": 8.5,
            "axes.titlesize": 9.5,
            "axes.labelsize": 8.5,
            "xtick.labelsize": 8,
            "ytick.labelsize": 8,
            "legend.fontsize": 7,
            "axes.linewidth": 0.7,
            "xtick.major.width": 0.6,
            "ytick.major.width": 0.6,
            # TrueType rather than the default Type 3, which some venues reject.
            "pdf.fonttype": 42,
        }
    )
    fig, ax = plt.subplots(figsize=(6.5, 4.3))
    fig.subplots_adjust(left=0.082, right=0.988, top=0.905, bottom=0.215)

    preservation = [row["preservation"] for row in rows]
    removal = [row["removal"] for row in rows]
    ax.set_xlim(min(preservation) - 0.018, max(preservation) + 0.014)
    ax.set_ylim(0.0, max(removal) * 1.09)

    ax.grid(axis="y", color="#e6e6e6", linewidth=0.5, zorder=0)
    ax.set_axisbelow(True)

    # The search admits rows down to tau - epsilon; the figure marks the floor
    # itself, since tau is what the paper's decision rule states.
    ax.axvline(tau, color="#444444", linewidth=0.9, zorder=1)
    for shift in (-0.05, 0.05):
        ax.axvline(tau + shift, color="#999999", linewidth=0.6, linestyle=(0, (2, 2)), zorder=1)

    for family, style in FAMILY_STYLE.items():
        for admissible, face in ((True, style["color"]), (False, "white")):
            subset = [
                item
                for item in rows
                if item["family"] == family and (item["preservation"] >= tau) == admissible
            ]
            if not subset:
                continue
            ax.scatter(
                [item["preservation"] for item in subset],
                [item["removal"] for item in subset],
                s=34,
                marker=style["marker"],
                facecolors=face,
                edgecolors=style["color"],
                linewidths=0.9,
                zorder=4 if admissible else 3,
            )

    present = [family for family in FAMILY_STYLE if any(r["family"] == family for r in rows)]
    handles = [
        Line2D(
            [],
            [],
            linestyle="",
            marker=FAMILY_STYLE[family]["marker"],
            markersize=5,
            markerfacecolor=FAMILY_STYLE[family]["color"],
            markeredgecolor=FAMILY_STYLE[family]["color"],
            label=FAMILY_STYLE[family]["name"],
        )
        for family in present
    ]
    handles.append(
        Line2D([], [], color="#444444", linewidth=0.9, label=rf"semantic floor $\tau={tau:.2f}$")
    )
    handles.append(
        Line2D(
            [], [], color="#999999", linewidth=0.6, linestyle=(0, (2, 2)), label=r"$\tau\pm0.05$"
        )
    )
    fig.legend(
        handles=handles,
        loc="lower center",
        bbox_to_anchor=(0.5, 0.008),
        ncol=4,
        frameon=False,
        handletextpad=0.5,
        columnspacing=1.6,
        labelspacing=0.45,
    )

    note = ax.text(
        0.018,
        0.035,
        r"filled: $S \geq \tau$" + "\n" + r"hollow: $S < \tau$",
        transform=ax.transAxes,
        fontsize=7.5,
        color="#333333",
        va="bottom",
        zorder=5,
    )

    ax.set_xlabel(r"Preservation $S$ (mean of BERTScore-F1 and COMET)")
    ax.set_ylabel("Removal rate")
    depth = max(row["depth"] for row in rows)
    ax.set_title(f"{row_name.upper()} search split, depth-{depth} settings", loc="left", pad=6)
    ax.xaxis.set_major_locator(MultipleLocator(0.05))
    ax.xaxis.set_major_formatter(FormatStrFormatter("%.2f"))
    ax.yaxis.set_major_locator(MultipleLocator(0.2))

    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    reserved = [note.get_window_extent(renderer)]
    overlaps = place_labels(fig, ax, rows, labels, reserved)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, format="pdf")
    plt.close(fig)
    print(f"{out.name}: {len(rows)} points, {overlaps} label overlap(s)")

    admissible_count = sum(item["preservation"] >= tau for item in rows)
    print(
        f"wrote {out}: {len(rows)} rows, depth {depth}, "
        f"{admissible_count} at or above tau={tau:.2f}"
    )


def main() -> int:
    args = parse_args()
    measurements_path = Path(args.measurements or f"results/measurements-{args.row}.jsonl")
    rows = load_measurements(measurements_path)
    plot(rows, row_name=args.row, tau=args.tau, labels=args.labels, out=Path(args.out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
