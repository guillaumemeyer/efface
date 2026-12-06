#!/usr/bin/env python3
"""Print every number the peer review cites, with its source file."""

import json
import pathlib
import sys

ROOT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
R = ROOT / "results"


def load(p):
    return json.loads((R / p).read_text())


def lines(p):
    return sum(1 for _ in (R / p).open())


print("== corpora and splits")
for row in ("g1", "g2"):
    n = lines(f"corpus-{row}-full.jsonl")
    b = load(f"breakdown-{row}.json")
    print(
        f"{row}: corpus={n} docs, held-out in breakdown={b['n_documents']}, "
        f"search={n - b['n_documents']}, tau={b['tau']}, epsilon={b['epsilon']}"
    )

print("\n== detection gates")
for row in ("g1", "g2"):
    d = load(f"detection/report-{row}.json")
    print(
        f"{row}: generated={d['generated_documents']} scored={d['scored_documents']} "
        f"tpr@a05={d['tpr_at_alpha']:.3f} wilson=({d['wilson_lower']:.3f},{d['wilson_upper']:.3f}) "
        f"calib={d['calibration_documents']} null_mean={d['null']['mean']:.4f} "
        f"null_var_scale={d['null']['variance_scale']:.4f}"
    )

print("\n== selection: recommended vs best admissible chain")
for row in ("g1", "g2"):
    b = load(f"breakdown-{row}.json")
    tau, eps = b["tau"], b["epsilon"]
    rec = b["recommended"]
    held = [c for c in b["chains"] if c["S"] >= tau]
    search = [c for c in b["chains"] if c["search_S"] >= tau]
    print(
        f"{row}: recommended={rec['strategy']} rem={rec['removal']:.3f} S={rec['S']:.3f} "
        f"search_rem={rec['search_removal']:.3f} search_S={rec['search_S']:.3f} "
        f"below_floor={b['below_floor_fraction']:.3f}"
    )
    if held:
        top = max(held, key=lambda c: c["removal"])
        print(
            f"   argmax held-out under S>={tau}: {top['strategy']} "
            f"rem={top['removal']:.3f} S={top['S']:.3f}"
        )
    if search:
        top = max(search, key=lambda c: c["search_removal"])
        print(
            f"   argmax search under search_S>={tau}: {top['strategy']} "
            f"search_rem={top['search_removal']:.3f}"
        )
    print(f"   admissible held-out: {len(held)}/{len(b['chains'])} at tau, "
          f"{len([c for c in b['chains'] if c['S'] >= tau - eps])}/{len(b['chains'])} at tau-eps")

print("\n== ablation deltas")
for row in ("g1", "g2"):
    a = load(f"ablation-{row}.json")
    ds = [r["delta"] for r in a["rows"]]
    print(
        f"{row}: rows={len(ds)} up={sum(1 for d in ds if d > 1e-9)} "
        f"down={sum(1 for d in ds if d < -1e-9)} flat={sum(1 for d in ds if abs(d) <= 1e-9)} "
        f"max_abs={max(abs(d) for d in ds):.3f} mistral_S_range="
        f"{min(r['mistral_S'] for r in a['rows']):.3f}-{max(r['mistral_S'] for r in a['rows']):.3f}"
    )

print("\n== transfer accounting")
t = load("transfer/report.json")
for arm, v in t["arms"].items():
    for cell, d in v["cells"].items():
        cell_ok = d["scored"] + d["failed_documents"] == d["n_documents"]
        flag = "" if cell_ok else "  <-- scored+failed != n"
        print(
            f"{arm:16s} {cell:12s} rem={d['removal']:.3f} S={d['preservation']:.3f} "
            f"n={d['n_documents']} scored={d['scored']} failed={d['failed_documents']}{flag}"
        )
