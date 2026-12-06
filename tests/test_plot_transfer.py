"""Transfer figure: both panels draw from the report and write one PDF."""

from __future__ import annotations

import json
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

import matplotlib  # noqa: E402

matplotlib.use("Agg")

from plot_transfer import load_arms, plot  # noqa: E402


def write_report(path: Path) -> None:
    cells = ["Control", "Best single", "Best pair", "Best triple"]
    arms = {}
    for index, name in enumerate(("synthid", "vllm_gumbel", "mistral_keyrings")):
        arms[name] = {
            "scheme": name,
            "cells": {
                cell: {
                    "removal": removal,
                    "preservation": 0.97 - 0.03 * position,
                    "wilson_low": removal - 0.01,
                    "wilson_high": removal + 0.01,
                }
                for position, cell in enumerate(cells)
                for removal in [0.1 * (position + 1) + 0.01 * index]
            },
        }
    path.write_text(json.dumps({"cells": cells, "arms": arms}), encoding="utf-8")


def test_load_arms_keeps_the_known_cells(tmp_path):
    report = tmp_path / "report.json"
    write_report(report)
    cells, arms = load_arms(report)
    assert cells == ["Control", "Best single", "Best pair", "Best triple"]
    assert set(arms) == {"synthid", "vllm_gumbel", "mistral_keyrings"}


def test_plot_writes_a_pdf(tmp_path):
    report = tmp_path / "report.json"
    write_report(report)
    cells, arms = load_arms(report)
    out = tmp_path / "transfer.pdf"
    plot(cells, arms, tau=0.80, out=out)
    assert out.exists()
    assert out.stat().st_size > 1000
