# Compute and API budget

Derived from the measured throughput in `docs/perf.md` and the preregistered
design in `PREREGISTRATION.md`. All figures are planning estimates, not results.

## Corpus size

| Item | Count |
| --- | --- |
| Generators | 2 |
| Domains | 4 |
| Prompts per domain | 100 |
| Keys per prompt | 3 |
| Watermarked documents | 2,400 |
| Search-split documents | 1,440 (60%) |
| Held-out documents | 960 (40%) |
| Unwatermarked calibration documents | 200 (100 per generator) |

## Generation

Measured rates: 34 tokens/s (OPT) and 20 tokens/s (Qwen). Assume 440 tokens per
document.

| Row | Documents | Seconds each | Hours |
| --- | --- | --- | --- |
| G1 OPT-1.3b | 1,200 | 12.9 | 4.3 |
| G2 SmolLM2-1.7B | 1,200 | 21.8 | 7.3 |
| Calibration, unwatermarked | 200 | 15.0 | 0.8 |
| **Total** | 2,600 | | **12.4** |

## Detection

Detector cost is 0.02–0.04 s per document. Search nodes are 12 singles, 96 pairs
(beam 8 × 12), and 96 triples (beam 8 × 12), for 204 nodes per generator.

| Item | Passes | Hours |
| --- | --- | --- |
| Search nodes × search-split documents | 204 × 1,440 | 2.4 |
| Held-out top chains and singles | ~22 × 960 | 0.2 |
| **Total** | | **2.6** |

## Attack calls

A node application is one attacker call per document, because prefix caching
reuses the output of every prefix. Nodes per generator: 204. Search-split
documents per generator: 720; held-out documents per generator: 480.

| Item | Count |
| --- | --- |
| Search node applications, both generators | 204 × 720 × 2 = 293,760 |
| Held-out applications for reported chains | ~22 × 480 × 2 = 21,120 |
| Total node applications | ~315,000 |
| Average input tokens | 500 |
| Average output tokens | 400 |
| Calls per node, average (multi-hop and cross-lingual use 2–3) | 1.5 |
| Effective calls | ~470,000 |

Both attackers are local, so this count is a wall-clock budget, not a bill. The
hours are in the last section of this file.

## Metric scoring

| Metric | Pairs | Rate (pairs/s) | Hours |
| --- | --- | --- | --- |
| BERTScore | 300,000 | 50 | 1.7 |
| COMET | 300,000 | 10 | 8.3 |
| BLEURT (Tier B) | 300,000 | 20 | 4.2 |
| MAUVE | per chain | — | 0.5 |
| Ablation rows | 6,000 | 20 | 0.1 |
| **Total** | | | **14.8** |

Scores are computed once per (document, node) pair and cached; the held-out
pass reuses them.

## Engineering and writing

| Item | Hours |
| --- | --- |
| Harness, tactics, metrics, search, reports | 55–65 |
| Paper, references, artifact, arXiv | 30–35 |

## Pessimistic case

If attacker calls cost 3× the estimate, API spend reaches about $500, which
stays inside the cap. If a stronger model is used throughout, the cap binds:
reduce beam width from 8 to 5, which cuts depth-3 nodes from 96 to 60, and
evaluate metrics on a 50% subsample of the search split. Both are recorded as
deviations before the main sweep.

## Total

| Resource | Estimate |
| --- | --- |
| Local compute | 30 hours |
| API spend | $0 |
| Engineering and writing | 85–100 hours |

## Local attackers (2026-11-28)

Both attackers moved to local vLLM checkpoints. The API line drops to zero and
the cost becomes wall clock on one GB10.

| Item | Count | Source |
| --- | --- | --- |
| Node applications, protocol used | ~197,000 calls | 26 depth-one strategies over ~720 documents, ~178 deeper nodes over 240 documents, shortlist re-score over 720, ~1.5 calls per node |
| Node applications, full-split design | ~470,000 calls | 315,000 applications × 1.5 calls, `docs/budget.md` above |
| Accepted-token price | $0.00 per call | local weights |
| Measured latency | 0.5–1.3 s per call | single stream, 1-sentence and 1,200-character inputs, 2026-11-28 |
| Server slots | 4 | `--max-num-seqs=4` in `compose.yaml` |
| Sweep wall clock | 4–14 h | 197,000 calls at 4–16 concurrent slots |

The server slot count sets the ceiling. Four slots serve about four calls per
second, so the sweep takes about 14 h. Sixteen slots take about 4 h. Raise
`--max-num-seqs` before a sweep, and record the value in the run manifest.

Metric scoring does not change: 120,000 pairs at 0.28 s per COMET pair on MPS,
less on CUDA. Report the GPU-hours from the run timestamps. Do not estimate
them, and do not report energy: it is not measured.

