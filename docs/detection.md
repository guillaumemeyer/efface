# Detection gate (W2.13, G2b)

Preregistered check (D10, §6a, R3): before any attack table, each generator row
must show an observed detection rate at α = 0.05 of at least 0.80 with a Wilson
lower bound of at least 0.70, on at least 200 watermarked documents of at least
150 tokens and at least 200 unwatermarked calibration documents.

## Procedure

```sh
python scripts/run_detection.py --row g1 --per-domain 25   # ~3 h on the M5
python scripts/run_detection.py --row g2 --per-domain 25
python scripts/decide_detection.py --rows g1 g2
```

`run_detection.py` is resumable. It

1. selects 25 prompts per domain from the search split and generates one
   document per prompt per key (300 documents per row);
2. generates 200 unwatermarked documents from held-out prompts and fits the
   normal null of D10 to their scores;
3. scores every watermarked document under its generating key with that null,
   dropping documents below 150 tokens and counting them;
4. writes `results/detection/{corpus,scores,calibration,null,report}-<row>`.

`decide_detection.py` recomputes TPR, Wilson bounds, TPR at 1% FPR, and the
calibration false-positive rates from the stored scores, then writes
`report.md` and `gate.json`.

## Outputs

| File | Contents |
| --- | --- |
| `corpus-<row>.jsonl` | Generation records with the generating key and manifest |
| `calibration-<row>.jsonl` | Unwatermarked texts, one row per document |
| `null-<row>.json` | Fitted null, calibration scores, diagnostics |
| `scores-<row>.jsonl` | Score, p-value, `n_eff`, tokens, detected flag per document |
| `report-<row>.json` | Per-row gate report |
| `gate.json` | G2b decision across rows |

A failing row stops before its singles table (W3.2). The paper then reports the
detection curve and draws no robustness conclusion from removal rates on that
row. A passing row prints its unattacked detection rate beside every attack
table.

## Measured throughput (2026-11-24)

Generation is about 20 s per document with the 200-token minimum, so one row
takes roughly 100 minutes for the watermarked set and 70 minutes for
calibration. Detection is negligible.
