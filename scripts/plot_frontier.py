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
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import FormatStrFormatter, MultipleLocator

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

CONTROL_TACTIC = "unicode_scrub"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--measurements", default=None)
    parser.add_argument("--row", default="g1")
    parser.add_argument("--out", default="paper/figures/frontier.pdf")
    parser.add_argument("--tau", type=float, default=0.80)
    parser.add_argument("--labels", type=int, default=6)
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
        name = TACTIC_NAMES.get(step["tactic"], step["tactic"].replace("_", " "))
        parts.append(f"{name} {intensity_text(float(step['intensity']))}")
    return " + ".join(parts)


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
) -> None:
    """Label the highest-removal rows without covering other points or labels."""
    if count <= 0:
        return
    labelled = sorted(rows, key=lambda row: row["removal"], reverse=True)[:count]
    # Candidate offsets in points, tried in order: compact first, then further out.
    offsets = [
        (6, 5),
        (7, -11),
        (-7, 5),
        (-7, -11),
        (12, 14),
        (-12, -16),
        (16, 2),
        (-16, -6),
        (2, 16),
        (-2, -18),
    ]
    renderer = fig.canvas.get_renderer()
    axes_bbox = ax.get_window_extent()
    point_xy = ax.transData.transform([(row["preservation"], row["removal"]) for row in rows])
    point_xy_list = [(float(px), float(py)) for px, py in point_xy]
    point_scale = fig.dpi / 72.0
    placed: list[Any] = list(reserved)

    def make(row: dict[str, Any], dx: int, dy: int) -> Any:
        ha = "left" if dx > 0 else "right" if dx < 0 else "center"
        va = "bottom" if dy > 0 else "top" if dy < 0 else "center"
        return ax.annotate(
            row["label"],
            xy=(row["preservation"], row["removal"]),
            xytext=(dx, dy),
            textcoords="offset points",
            ha=ha,
            va=va,
            fontsize=7.5,
            color="#222222",
            zorder=7,
            bbox=dict(boxstyle="round,pad=0.18", facecolor="white", edgecolor="none", alpha=0.9),
            arrowprops=dict(arrowstyle="-", color="#666666", lw=0.45, shrinkA=3, shrinkB=2.5),
        )

    for row in labelled:
        best: tuple[int, int] | None = None
        best_cost = 1_000
        own = (row["preservation"], row["removal"])
        start_x, start_y = (float(value) for value in ax.transData.transform(own))
        for dx, dy in offsets:
            annotation = make(row, dx, dy)
            fig.canvas.draw()
            bbox = annotation.get_window_extent(renderer)
            outside = not (
                axes_bbox.contains(bbox.x0, bbox.y0) and axes_bbox.contains(bbox.x1, bbox.y1)
            )
            point_hits = sum(
                bbox.contains(px, py)
                for other, (px, py) in zip(rows, point_xy_list, strict=False)
                if other is not row
            )
            end_x = start_x + dx * point_scale
            end_y = start_y + dy * point_scale
            line_hits = sum(
                distance_to_segment(px, py, start_x, start_y, end_x, end_y) < 5.0
                for other, (px, py) in zip(rows, point_xy_list, strict=False)
                if other is not row
            )
            label_hits = sum(bbox.overlaps(other) for other in placed)
            cost = (100 if outside else 0) + 10 * point_hits + 10 * line_hits + label_hits
            annotation.remove()
            if cost == 0:
                best = (dx, dy)
                break
            if cost < best_cost:
                best_cost = cost
                best = (dx, dy)
        if best is None:
            continue
        annotation = make(row, *best)
        fig.canvas.draw()
        placed.append(annotation.get_window_extent(renderer))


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
    place_labels(fig, ax, rows, labels, reserved)

    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, format="pdf")
    plt.close(fig)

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
