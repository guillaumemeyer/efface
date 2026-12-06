# Claims and their sources

Every quantitative sentence in the abstract, the introduction findings, the
discussion, and the conclusion maps to a file in `results/` or to a generated
table. Sentences without a source were deleted. Verified 2026-12-06 against
the tree tagged `v0.2.0` and the files below.

## Abstract

| Claim | Source |
| --- | --- |
| Two-tactic chains remove 0.88 to 0.92 of the marks, preservation stays between 0.81 and 0.86 | `results/breakdown-g1.json` (0.878, S 0.812), `results/breakdown-g2.json` (0.917, S 0.858) |
| Removal rises with chain depth in all three arms | `results/transfer/report.json` |
| The single-to-pair step is significant in one arm and marginal in a second | `results/transfer/report.json`, `arms.mistral_keyrings.single_pair_mcnemar` (5.6e-09); `arms.vllm_gumbel.single_pair_mcnemar` (0.040, Holm 0.079) |
| The ranking over three cells is descriptive, so the result is a directional replication | `results/transfer/report.json` (Spearman on three cells; smallest two-sided p is 0.333) |

## Introduction findings

| Claim | Source |
| --- | --- |
| 956 held-out documents, 2 generators, 4 domains | `results/corpus-g1-full.jsonl` (476), `results/corpus-g2-full.jsonl` (480); `data/manifest.json` (4 domains) |
| G1: best single 0.809 at S 0.834; best pair 0.878 at S 0.812; best triple 0.838 at S 0.814 | `results/breakdown-g1.json` |
| G2: best single 0.867 at S 0.888; best pair 0.917 at S 0.858; best triple 0.892 at S 0.864 | `results/breakdown-g2.json` |
| The third step costs 0.040 and 0.025 removal | Difference of the pair and triple cells in the two breakdown files |

## Second-attacker ablation

| Claim | Source |
| --- | --- |
| G1 Spearman 0.764, largest change 0.105; G2 Spearman 0.505, largest change 0.035 | `results/ablation-g1.json`, `results/ablation-g2.json` |
| Every G1 Mistral chain sits below the 0.78 floor (S 0.695 to 0.723) | Same files, `mistral_S` |
| Every row reports `failed_documents: 0` | `results/ablation-g{1,2}.jsonl` |
| 31.5% of G1 and 9.2% of G2 held-out documents fall below τ | `below_floor_fraction` in `results/breakdown-g{1,2}.json` |

## Discussion

| Claim | Source |
| --- | --- |
| G1 pair adds 0.069 removal for 0.022 S; G2 adds 0.050 for 0.030 | Differences in `results/breakdown-g{1,2}.json` |
| Both orders of instruction paraphrase and MLM infilling reached the G1 shortlist and differ by 0.002 (0.847, 0.845) | `results/search-summary-g1.json` and the chain list in `results/breakdown-g1.json` |
| Wall clock 55.3 h and 48.3 h; API spend zero | `results/runlog-g1.json`, `results/runlog-g2.json` |

## Conclusion

The conclusion carries no number. Its claims are the existence of the
protocol, the held-out frontier, and the scope limits, which Sections 3, 5,
and 9 state.

## Null calibration

| Claim | Source |
| --- | --- |
| Split-half false-positive rate is 0.045 on G1 and 0.018 on G2 at a nominal 5% | `results/detection/null-split-half-g{1,2}.json` |
| The Unicode control tracks one minus the detection rate | `paper/tables/intensity-g1.tex`, `paper/tables/ablation-g1.tex` |
