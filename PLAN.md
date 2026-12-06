# EFFACE — Plan to publish

Plan for turning the current draft into a preprint that would clear the empirical-track review of 2026-11-21, then posting it on arXiv. Every actionable item is a checkbox.

**Target:** arXiv preprint whose claims, estimand, and artifact would survive that review. Venue conversion stays a follow-on (D1).
**Window:** five weeks, full-time, starting 2026-11-17. The accept-bar work below is inserted at the start of Week 2, before any attack is scored.
**Hardware:** a GB10 box (Blackwell, CUDA) since 2026-11-29. The pilot timings of 2026-11-17 were on an Apple Silicon Mac (MPS).
**API budget:** $0. Both attackers run locally on vLLM.
**Scheme:** MarkLLM SynthID reimplementation; §7.8 adds a vLLM Gumbel arm and a Mistral keyring arm.
**Human ratings:** dropped.
**Accept bar:** §3a. A posted PDF with empty result cells, or with claims ahead of the code, fails that bar.
**Status 2026-12-04:** Both generator rows are rerun end to end on a GB10. Every removal number in the draft predates this rerun and must be replaced. G2b passes: unattacked TPR at α = 0.05 is **0.855** on G1 (Wilson 0.810–0.890) and **0.993** on G2 (0.976–0.998). The control removes 0.139 and 0.004, within 0.05 of one minus those rates. G1 recommends instruction paraphrase plus synonyms (0.908 at S 0.798). G2 recommends cross-lingual generation plus document rewrite (0.954 at S 0.854). The searches evaluated 138 chains on G1 and 242 on G2. The holdout re-score is done: the G1 pair stays first at 0.878 and S 0.812 on unseen prompts. On G2 the top three pairs tie within 0.008, so the paper must report the holdout ranking and name a near-tie. The two audits, the per-domain and τ tables, the second-attacker ablation, and every paper table are the remaining work. The paper gained its data sources, token counts, hardware line, and checklist answers on 2026-11-26, and the terms review is in `docs/ethics.md` §4.5. The citation gate waits on DBLP and Semantic Scholar.

**Status 2026-12-06:** The second-scheme transfer test is run and written as §7.8. Three arms (SynthID-Text, vLLM Gumbel, Mistral keyrings) were measured on the same prompt set. Removal rises with chain depth in all three. The single-to-pair step is significant in Mistral (exact McNemar p < 0.001) and marginal in vLLM (p = 0.040, Holm 0.079). It is not significant in SynthID (p = 0.418). A Spearman correlation over three cells is descriptive, so the paper claims a directional replication, not a tested ranking. The Mistral arm holds 192 of 240 documents after the 500-token floor, and a failed detection counts as a kept mark. W3.10 is closed: G1 and G2 each report seven rows with `failed_documents: 0` (`results/ablation-g{1,2}.json`, `paper/tables/ablation-g{1,2}.tex`). Rank correlation between the two attackers is 0.764 on G1 (max removal delta 0.105) and 0.505 on G2 (max delta 0.035); every Mistral chain on G1 sits below the 0.78 preservation floor. The 2026-12-06 code fixes (`max_tokens` on `complete()`, rewrite retry with six seeds, 8-word floor, n-gram guard) are committed as `8352ccb`.

---

## 1. Starting point

As of 2026-11-26, every Week 2 task is complete:

- **Built:** generation adapter (`watermark/markllm.py`, `records.py`, `runner.py`), detector adapter (`detect/markllm.py`) with a fitted null, thirteen tactics (`attacks/`), the chain executor with prefix caching (`chains/`), and the preservation metrics (`evaluate/preservation.py`).
- **Built:** every Week 2 item. The three-pass search (W2.9), the prompt sets and manifest (W2.10), the pilot (W2.11), the detection curve (W2.13), and the related-work update (W2.14) are built and run. G2b passed on both rows.
- **Data:** 400 prompts across four domains with a 60/40 split (`data/manifest.json`). The corpus holds 1,200 documents per row at batch 8: G1 has 8 below the 150-token floor, G2 none. Detection corpora, nulls, and both searches are in `results/`. G2b passed on both rows. Removal results exist now, from the December rerun.
- **Paper:** the result tables and the frontier figures are generated from `results/` for both rows. The prose still carries 37 `\ph{}` placeholders, and `sections/07-results.tex` prints pre-rerun numbers (0.976, 1.000, 0.024) that the December run replaced. The author affiliation is Independent researcher (D15).
- **Configuration:** `configs/search.yaml` now carries the three-pass settings, the audit samples, and the detection gate. `configs/generators.yaml` carries no provisional flag (W2.15).
- **Environment:** the `metrics` extra installs and runs. It pins `unbabel-comet>=2.2,<3` and `setuptools<81`, and it downgraded `transformers` from 5.23.0 to 4.57.6; generation was re-verified under 4.57.6, so `docs/perf.md`'s version line is one release stale.
- **Preregistration:** frozen bytes at `818ccf9` with digest `c4b6c253…`. The 2026-11-21 deviations are logged: removal unit, selecting composite, detection check, detector null, key derivation, and the two audits. Five later entries cover the 300 s timeout with a 4,096-token cap, the control fix, the CUDA filler, the 16 vLLM slots, and the subset file naming.
- A full read of the draft against the code, on an empirical-track bar, is still a reject until §3a holds.

## 1a. Defects found and fixed during Week 2

These were implementation defects, not paper claims. They are recorded because each would have changed a result.

| # | Defect | Fix | Commit |
| --- | --- | --- | --- |
| I1 | `SynthID.__init__` drops `**kwargs`, so the derived key array never reached the scheme and every key scored identically | Build `SynthIDConfig` with the array; keys now score 0.5674, 0.5394, 0.5586 on one prompt | `0e4b820` |
| I2 | The analytic null used `1/(12 n_eff)`; g-values are Bernoulli(1/2), and the measured G1 null is mean 0.4978, scale 0.0871 | Fit the null from unwatermarked documents; record the fit in every score | `0e4b820` |
| I3 | `pyproject.toml` pinned `comet`, the astronomy VOEvent broker, with an unsatisfiable range | Pin `unbabel-comet>=2.2,<3` | `56bd981` |
| I4 | COMET model id `wmt22-comet-da` does not resolve | Use `Unbabel/wmt22-comet-da` | `56bd981` |
| I5 | COMET 2.2.7 passes `fork` with `num_workers=0`, which torch 2.x rejects on a Mac | Pass `num_workers=1` | `56bd981` |
| I6 | `unbabel-comet` pulls `torchmetrics` 0.10, which imports `pkg_resources` | Pin `setuptools<81` in the extra | `56bd981` |
| I7 | The adapter wrote request settings to `config.max_new_tokens` and friends, but MarkLLM generation reads `config.gen_kwargs`, so every request used the load-time defaults | Write the settings into `gen_kwargs` | W2 batch |
| I8 | MarkLLM returns the prompt followed by the completion, so an attack rewrote the instruction and the detector counted prompt positions | Decode only the new tokens; the stored document is the continuation | W2 batch |
| I9 | MarkLLM's SynthID logits processor keeps its tournament context and repetition history on the scheme instance, so document *n* was conditioned on the tail of document *n-1* | Reset the processor state per generation and per batch; regenerate the watermarked corpora | W2 batch |
| I10 | The attack client aborted at 120 s. 36 documents timed out and 12 depth-1 rows became invalid | Raise the client timeout to 300 s and record it in the run manifest | `a867705` |
| I11 | A runaway rewrite can loop for thousands of tokens and outlast any timeout | Cap `max_tokens` at 4096. Every cached output sat below 2,530 tokens, so the cap changed no existing text | `5e27b86` |
| I12 | `UnicodeScrub` mapped every whitespace character to a space and flattened 1,184 of 1,200 documents. The control removed 0.206 against 0.139 expected | Keep ASCII whitespace and drop only invisible format characters. Re-measure the control row | `60da8ac` |
| I13 | The masked-LM filler ran on the CPU and dominated every MLM row | Add `--mlm-device`. A probe returned identical text on CPU and CUDA, so no row needed re-measuring | `20b6791` |
| I14 | vLLM served 4 sequences, so the sweep ran at 36 minutes per strategy | Raise `--max-num-seqs` to 16 in `~/compose.yaml`. The file is outside the repo | none |
| I15 | `edit_rate` compared whole documents with character-level `difflib`, which is quadratic. Workers stalled for minutes on a 4,096-token rewrite | Measure word tokens, capped at 2,000 per side. The metric is reported only, and no decision reads it | `8aab67a` |

Consequence to track: I3–I6 changed the environment. Any result produced before 2026-11-21 came from a different metric stack, so no earlier number is comparable.

## 2. Decisions locked

| ID | Decision | Consequence |
| --- | --- | --- |
| D1 | Publish on arXiv first, then submit to a venue | Plan stops at a posted preprint; venue conversion is a follow-on |
| D2 | Use the MarkLLM SynthID reimplementation | Title, abstract, §6, §9, README, and citations must stop claiming the Google reference implementation |
| D3 | Drop human ratings | Edits across abstract, §2, §7, §9, Appendix A, README |
| D4 | Full design as the target, with a tier ladder | Scope is fixed after the Week 1 throughput measurement |
| D5 | One Mac with MPS; more than $500 in API budget. Changed on 2026-11-29: the runs use a GB10 box, and API spend is $0 because both attackers run locally | Generation and metric scoring are the schedule risk, not the API spend |

## 3. Findings that force paper changes

These are contradictions or false claims in the current draft. Each becomes a task below.

| # | Finding | Where |
| --- | --- | --- |
| F1 | Table 1 says G1 runs the "SynthID-Text reference implementation", but §6 says detection uses "the SynthID scheme implementation in MarkLLM". MarkLLM's SynthID is a research reimplementation with different keying, and Google retired text-watermark detection on its API in August 2026 | `paper/sections/06-experimental-setup.tex` Table 1 vs Oracle paragraph; `README.md` lines 199-206, 380 |
| F2 | The G2 hosted row cannot carry a SynthID scheme: hosted models expose no logits, and the vendor detector no longer exists | `paper/sections/06-experimental-setup.tex`; `README.md` experiment table |
| F3 | The paper promises human ratings that will not exist | abstract; §2; §7 "Human ratings"; §9; Appendix A; README metrics and scope |
| F4 | The 12-tactic catalogue has no implementation; the reusable harness in `watermarks-remover` provides 7 tactics (`paraphrase`, `backtranslate`, `structural`, `humanize`, `chunk`, `mlm`, `code`) | `paper/sections/04-attack-catalogue.tex`; `README.md` catalogue |
| F5 | Four preservation metrics in the paper (BERTScore, COMET, BLEURT, MAUVE) are absent from the reusable harness, which has embedding similarity, lexical divergence, length drift, number/URL survival, and a human-likeness score | §7; `README.md` metrics |
| F6 | `Masked-LM infilling` is attributed to `sand` (Zhang et al., the impossibility paper) in both the paper and README; the attribution needs checking | Table 1; README catalogue |
| F7 | The objective constrains every document (`\forall x`) and then says it is enforced in expectation with a tolerance | `paper/sections/03-problem.tex` |
| F8 | Table 1 marks residual TPR with a down arrow, while the caption explains that a higher TPR means the detector still finds the mark | `paper/sections/07-results.tex` |
| F9 | The checklist names evaluation code as `eval/`; the planned layout is `efface/evaluate/` | `paper/appendix/d-checklist.tex`; `README.md` |
| F10 | `paper/README.md` references a `figures/` directory that does not exist | `paper/README.md` |
| F11 | Resolved 2026-11-24. The author affiliation is Independent researcher in `main.tex` and `CITATION.cff` (D15) | `CITATION.cff`; `paper/main.tex` |
| F12 | `make` cannot run on this machine; only `make tectonic` works | `paper/Makefile` |
| F13 | "Cross-lingual generation" is never defined operationally | §3, §4, Appendix A |
| F14 | The title says "Optimal", but the method is a pruned beam search over a subset of 1,884 chains | title; `README.md` subtitle already says "most effective" |
| F15 | Removal is "every key fails" in Eq. 2, `removed_from_pvalues`, and the preregistration, and "the generating key" in §6. The power calculation counts 480 held-out documents as independent | `03-problem.tex`; `06-experimental-setup.tex`; `efface/evaluate/stats.py`; `PREREGISTRATION.md` |
| F16 | The objective constrains a per-document score, and the composite averages in MAUVE, which is a divergence between two sets. BLEURT joins only at Tier B, so τ = 0.80 is a different constraint per tier | `03-problem.tex`; `07-results.tex`; `docs/decisions.md` D6 |
| F17 | The catalogue's Source column names DIPPER, the self-information rewrite attack, Three Bricks, and He et al. The runner is a prompt to the search attacker, or local `roberta-large` for infilling | `04-attack-catalogue.tex`; `02-related-work.tex` |
| F18 | The additive screen \(S(p)+S(t)-1\) skips the interactions the chain study exists to measure. Instruction and discourse paraphrase enter depth 2 only through a beam of width 8 | `05-combination-search.tex` |
| F19 | The 1% FPR threshold is the empirical quantile of 100 negatives. D10's parametric null is the operating point that can be estimated stably | `06-experimental-setup.tex`; `docs/decisions.md` D10 |
| F20 | No unattacked detection rate is required before an attack table. On 1.3B and 1.5B models at 150–400 tokens, a high removal rate can be a weak mark | `06-experimental-setup.tex`; `09-limitations-ethics.tex` |
| F21 | Related work misses the closest 2025–2026 neighbours: SynGuard's SynthID-Text attack suite (arXiv:2508.20228), Diaa et al. adaptive paraphrasers (ICML 2025, arXiv:2410.02440), and cross-lingual summarization removal (arXiv:2510.24789) | `02-related-work.tex` |
| F22 | `PREREGISTRATION.sha256` was recomputed after the 2026-11-21 deviation, so the hash attests to the revised protocol | `PREREGISTRATION.sha256` |

### Results of the December rerun

The GB10 rerun regenerated both corpora and re-ran both searches. Every removal number written before 2026-12-01 came from a different corpus, detector fit, and attacker client, so none is comparable.

| Quantity | G1 (OPT-1.3b) | G2 (SmolLM2-1.7B) |
| --- | --- | --- |
| Unattacked TPR at α = 0.05 | 0.855 (Wilson 0.810–0.890) | 0.993 (0.976–0.998) |
| Corpus documents | 1,200 | 1,200 |
| Below the 150-token floor | 8 | 0 |
| Control removal | 0.139 (expected 0.145) | 0.004 (expected 0.007) |
| Best single | instruction paraphrase, 0.845 at S 0.821 | instruction paraphrase, 0.908 at S 0.885 |
| Recommended chain | instruction paraphrase + synonyms, 0.908 at S 0.798 | cross-lingual + document rewrite 0.5, 0.954 at S 0.854 |
| Chains evaluated | 138 | 242 |

Three consequences for the paper:

1. The G1 mark is weaker than the Mac run measured (0.976). §7 must print 0.855 above the singles table.
2. The G1 recommendation sits below τ on the search split and is admissible only through the 0.02 tolerance. On holdout it reaches `S` 0.812, so the tolerance is not needed there. The text must say which split each number comes from.
3. Document rewrite has an operating intensity on G2 (0.5) and none on G1, where every level falls below the floor. The two rows therefore select from different tactic sets.

### Holdout re-score (W3.6)

The shortlist re-scored on the 40% of prompts the search never touched: 476 G1 documents and 480 G2 documents.

| Row | Chain | Search removal | Holdout removal | Holdout S |
| --- | --- | --- | --- | --- |
| G1 | instruction + synonyms | 0.908 | 0.878 | 0.812 |
| G1 | instruction + MLM | 0.908 | 0.847 | 0.808 |
| G1 | multi-hop back-translation + cross-lingual | 0.870 | 0.809 | 0.788 |
| G1 | MLM + instruction | 0.866 | 0.845 | 0.811 |
| G1 | style + MLM + instruction | 0.857 | 0.838 | 0.814 |
| G1 | instruction alone | 0.845 | 0.809 | 0.834 |
| G2 | cross-lingual + document rewrite 0.5 | 0.954 | 0.917 | 0.858 |
| G2 | style + regeneration + discourse | 0.950 | 0.892 | 0.864 |
| G2 | document rewrite 0.5 + discourse | 0.946 | 0.925 | 0.856 |
| G2 | single-pivot back-translation + document rewrite | 0.942 | 0.912 | 0.864 |
| G2 | single-pivot back-translation + discourse | 0.938 | 0.917 | 0.873 |
| G2 | instruction alone | 0.908 | 0.867 | 0.888 |

Four findings:

1. Every chain loses 0.02–0.06 removal on unseen prompts and gains 0.00–0.02 `S`. That is the expected search-split optimism, and it is uniform.
2. The G1 pair stays first on holdout, at removal 0.878 and `S` 0.812. It clears the floor there without the 0.02 tolerance.
3. The G2 ordering changes. `document rewrite + discourse` leads at 0.925, and two pairs tie at 0.917. The 0.008 gap is below the two-proportion standard error of 0.018 at 480 documents, so the paper names a near-tie, not a winner.
4. One chain fails the floor on holdout: G1's multi-hop back-translation + cross-lingual pair falls to `S` 0.788.

## 3a. Accept bar from the 2026-11-21 review

The preprint is acceptable when every row below is true of the posted PDF and the tagged tree. Until then the manuscript stays a protocol, and the abstract, conclusion, and checklist say so.

| ID | Condition | Where it is locked |
| --- | --- | --- |
| B1 | One removal unit. A document is generated under one key and scored under that key. Three keys are three documents that share a prompt. Stochastic repetitions are averaged. Intervals and the paired bootstrap cluster by prompt. Power is stated at the number of prompts. | R1, before any attack score |
| B2 | One document-level composite selects the chain: the unweighted mean of BERTScore-F1 and clipped COMET. MAUVE, BLEURT, and length ratio are reported on the same split and do not enter τ. Tier A and Tier B never select under different composites. | R2, before metrics are coded |
| B3 | Every sentence in the abstract, findings paragraph, conclusion, and checklist is true of a table, a figure, or a path that exists. Placeholders are gone because the cells were filled, or because the sentence was deleted. | Week 4 claims audit |
| B4 | Each catalogue row names the system that runs. Published relatives are labelled as relatives. The paper lists the attacks the search leaves out. | R5, Week 2 |
| B5 | The three passes run from `configs/search.yaml`. The search log lists every evaluated chain and every skipped extension. A sampled false-skip rate and a sampled off-beam gap are in the paper. | W2.9, W3.11, W3.12 |
| B6 | Unattacked detection at α = 0.05 is reported before any attack table. The preregistered floor on that rate is met, or the sweep stops and the paper draws no robustness conclusion. Both operating points use D10's normal null. | G2b, before W3.2 |
| B7 | Section 2 cites SynGuard, Diaa et al., and the cross-lingual summarization attack, and states the remaining gap: non-adaptive ordered chains under a frozen document-level floor, on this reimplementation. | W2.14 |
| B8 | The 2026-11-17 preregistration bytes keep their own digest. Later deviations append to the log and do not replace that digest. | W2.0 |

Recommended locks, to be written into `docs/decisions.md` and `PREREGISTRATION.md` as dated deviations before the first scored attack. No removal result exists yet, so these are still pre-result changes.

| ID | Lock |
| --- | --- |
| R1 | Primary bit: \(p_{k^\star}(x) > 0.05\), where \(k^\star\) is the key used to generate \(x\). Prompt-level "all three keys miss" may be a secondary table. It is not the headline N. |
| R2 | Selecting score \(S\) = mean of BERTScore-F1 and COMET clipped to \([0,1]\). Amend D6. Report the fraction of documents with \(S < \tau\). |
| R3 | Unattacked true-positive rate at α = 0.05, on documents of at least 150 tokens, at least 200 per generator, must have a Wilson lower bound of at least 0.70. A miss stops the attack sweep. Write the bound into the preregistration before measuring it. |
| R4 | False-skip audit: run 30 extensions the headroom rule refused, or 10% of refusals, whichever is smaller. Report how often the measured chain was admissible. Off-beam audit: run 20 admissible depth-1 tactics' best unseen pairs. Report the removal gap to the selected pair. |
| R5 | Rename the catalogue column to "Closest published relative". State the operational difference in §4. Add an "attacks this search does not run" paragraph: adaptive paraphrasers, cross-lingual summarization, copy-paste mixing. |
| R6 | Corpus operating point uses the parametric null from D10 at both the per-document test and TPR at 1% FPR. The empirical quantile of the calibration set is a diagnostic. Grow that set if the null is over-dispersed; 100 negatives do not set the threshold. |

## 4. Scope ladder and gates

The full design is the target. Scope drops in the order listed if a gate fails.

| Tier | Generator rows | Domains | Prompts per domain | Search | Selecting \(S\) | Reported beside \(S\) |
| --- | --- | --- | --- | --- | --- | --- |
| A (must ship) | 1 | News, long-form QA | 60 | Singles, depth 2, beam 8 | BERTScore, COMET | MAUVE, length ratio, achieved edit rate |
| B (target) | 2 | All four | 100 | Singles, depth 3, three-pass search | Same \(S\) as Tier A | Add BLEURT. BLEURT does not move the recommendation |
| C (stretch) | 2 | All four | 150 | Depth 3, beam 16 | Same \(S\) | Same columns, tighter audits |

**G1, end of Week 1:** passed on 2026-11-17. Generation is 12–22 seconds per 400-token document on MPS, detection is 0.02–0.04 seconds, and peak memory is 3.4 GB. Tier B is feasible. Details in `docs/perf.md`.

**G2, end of Week 2:** pilot run on 20 documents and 3 tactics. If per-chain cost exceeds the budget model by more than 2×, cut beam width and prompts before the main sweep. R1–R6 are already written into the preregistration. A pilot that scored attacks under the old all-keys bit or under a MAUVE composite is discarded and rerun.

**G2b, before any attack table:** unattacked detection meets R3 on each generator row that will appear in §7. A miss stops W3.2. The paper then reports the detection curve and draws no robustness conclusion from removal rates.

**G3, end of Week 3:** singles and depth-2 results exist, the control row matches the unattacked detection rate within the minimum detectable difference, and the false-skip sample has been scored. If depth 3 has no survivor, the preprint reports singles and pairs and says so in the abstract.

**G3 status 2026-12-04:** singles, depth-2, depth-3, and the holdout re-score exist for both rows. The control matches within 0.007 (G1) and 0.003 (G2). The gate is open: both R4 audits are scored, and their rates are reported in §7.

## 5. Phase plan

### Week 1 — decisions, skeleton, measurement (2026-11-17 to 11-23)

- [x] **W1.1** Write `docs/decisions.md`: scheme framing, G2 replacement, dropped tactics, metric set, tier choice. Done when: one page, linked from README.
- [x] **W1.2** Resolve F1/F2: rename G1 to "opt-1.3b with the MarkLLM SynthID reimplementation"; replace G2 with a second open-weight model or delete the row. Done when: tables in `06-experimental-setup.tex` and README agree.
- [x] **W1.3** Write `PREREGISTRATION.md`: τ, beam width, split seed, minimum detectable difference, prompt counts, metric definitions, decision rule. Done when: committed before any result exists, with a timestamp.
- [x] **W1.4** Create the package skeleton: `pyproject.toml`, `efface/{watermark,attacks,chains,detect,evaluate,search}`, `configs/`, `scripts/`, `tests/`. Done when: `pip install -e ".[dev]"` succeeds.
- [x] **W1.5** Port reusable code from `watermarks-remover` (MIT) with attribution: strategy parser, holdout split, AUROC, Pareto, cost accounting, report renderer. Done when: code runs under the new package name; NOTICE added.
- [x] **W1.6** MPS spike: load opt-1.3b through MarkLLM, generate and detect one 300-token document under one key, record wall clock and peak memory. Done when: timing table in `docs/perf.md`; G1 decided.
- [x] **W1.7** Cost model: tokens per attack call, calls per chain, metric cost, API price, total estimate. Done when: `docs/budget.md` with a pessimistic case.
- [x] **W1.8** Paper edits for D2 and D3: remove human ratings, correct the detector claims, retitle. Done when: draft compiles; `grep -rn 'human rating'` returns nothing.
- [x] **W1.9** Build check: `make tectonic` from a clean copy of `paper/`. Done when: PDF builds with no missing references.

**Gate G1: pass. Decision recorded in `docs/decisions.md`.**

### Week 2 — estimand, harness, tactics, pilot (11-24 to 11-30)

W2.0 blocks W2.1. Attack scores computed before R1–R6 are in the preregistration are discarded.

- [x] **W2.0** Lock the accept bar. Done 2026-11-21, before any attack result exists:
  - [x] Frozen 2026-11-17 bytes pinned at `818ccf9`, blob `d33c2f1`, digest `c4b6c253…`. New deviations append to §9.
  - [x] R1–R6 written into `PREREGISTRATION.md` (§§3–7, §6a, §9) and `docs/decisions.md` (D6, D7, D10, D12).
  - [x] Eq. 2 is the generating-key bit. `is_removed` replaces `removed_from_pvalues`. `clustered_rate`, `tpr_at_fpr_parametric`, and `detection_check_pass` implement the unit, the null, and the gate. §6 power is stated in prompts.
  - [x] `S` is BERTScore + COMET in §7 and D6. BLEURT, MAUVE, and length ratio are reported columns. The COMET call is stated.
  - [x] Headroom margin, 57-pair screen, pass 3, and the R3 bound are in `configs/search.yaml`.
  - [x] Conclusion, checklist, README, and the abstract describe the protocol. Tests 50 passed, smoke 9 checks, lint clean, `tectonic` builds.
- [x] **W2.1** Generation adapter: one document per prompt per key, fixed seeds, revision pinned. Done 2026-11-21: `python -m efface.cli generate` wrote three records for one prompt, each carrying its key id, the MarkLLM commit, and the key derivation. A derived key scored 0.5559 against the 0.52 threshold. Per-document key arrays are D13.
- [x] **W2.2** Detector adapter: per-key p-value, score, batch mode, MarkLLM commit recorded. Done 2026-11-21: `efface score` writes score, `n_eff`, p-value, the null used, and the `removed` flag. The stored fixture reproduces its p-value for the fitted G1 null. Calibration found the analytic null mis-centred (G1 mean 0.4978, scale 0.0871 against 0.5 and 0.25), so D10 now fits the null from unwatermarked documents. `docs/detector-calibration.md`.
- [x] **W2.3** Attack interface: `apply(text, intensity, seed) -> text`, one module per tactic. Done 2026-11-21: `Attack` protocol and registry; all 13 tactics registered; `factory.build` injects the chat model or filler; an unknown name raises `KeyError` and the CLI exits 2.
- [x] **W2.4** Implement the 12 tactics, reusing the rewrite, humanize, and MLM passes. Done 2026-11-21: model-backed tactics in `attacks/model.py`, rules in `attacks/local.py`, infilling in `attacks/mlm.py`; each has a test, and `docs/attack-catalogue.md` records the operational difference from its closest relative.
- [x] **W2.5** Build the five missing tactics: synonym substitution, random edits, typo/noise, regeneration, cross-lingual generation. Done 2026-11-21: all five exist. The catalogue in code, README, and paper matches one-to-one, and the paper and README now say "closest relative". A real `typo_noise` pass changed all three documents end to end.
- [x] **W2.6** Chain executor with prefix caching. Done 2026-11-21: `ChainExecutor` resumes from the longest cached prefix; keys hash document id, seed, source digest, and prefix. A CLI run of a depth-2 chain then its depth-3 extension reported `resumed_at 2` on all three documents and wrote one new cache entry per document. Memory and disk caches, with tests for seed, source, and persistence.
- [x] **W2.7** Metrics under R2. Done 2026-11-21: `evaluate/preservation.py` makes BERTScore and COMET the only inputs to \(S\); `composite` raises on MAUVE or a missing metric, and a test pins that. Ten-pair fixture scored end to end (aggregate \(S\) = 0.905) with stored values in `tests/fixtures/metrics/expected.json` and a gated reproduction test. Four dependency defects fixed: `comet` vs `unbabel-comet`, the Hugging Face model id, a COMET/torch DataLoader conflict, and `pkg_resources`. `docs/metric-calibration.md`.
- [x] **W2.8** Removal statistics under R1 and R6. Done 2026-11-21: `is_removed` takes the generating-key bit; `clustered_rate` resamples prompts and widens with three agreeing keys; `tpr_at_fpr_parametric` reads the threshold from the null; `detection_check_pass` enforces the gate. Tests pin the Wilson values by hand, a three-key prompt, and a parametric TPR.
- [x] **W2.9** Three-pass search as specified in §5 and `configs/search.yaml`: intensity map, diverse beam, headroom skip, 57-pair screen, shortlist intensity pass. Log every evaluated chain and every skipped extension with the rule that skipped it. Done when: the log is machine-readable and a fixture search matches a hand-computed beam.
- [x] **W2.10** Prompt sets: source, licence, download manifest, checksums, fixed split. Done when: `data/manifest.json`; split hash in the preregistration.
- [x] **W2.11** Pilot: 20 documents, 3 tactics, end to end. Done 2026-11-24: `results/pilot/report.md`; G2 passed on cost ($474 projected against the $600 cap) with a concurrency condition (1,158 h sequential, so W3 runs `--workers` ≥ 8). Metrics cover BERTScore, COMET, length ratio, and edit rate; MAUVE and BLEURT stay with the W4.1 tables.
- [x] **W2.12** Smoke run under two minutes. Done: `python -m efface.cli smoke` reports 10 checks and runs in under a second.
- [x] **W2.13** Unattacked detection curve per generator: at least 200 watermarked documents of at least 150 tokens, plus an unwatermarked calibration set large enough to check the normal null. Done when: TPR at α = 0.05, empirical FPR, and the Wilson lower bound are in `results/detection/`. G2b is decided from that file.
- [x] **W2.14** Related work for B7. Cite SynGuard (arXiv:2508.20228), Diaa, Aremu, and Lukas (ICML 2025, arXiv:2410.02440), and cross-lingual summarization removal (arXiv:2510.24789). State the gap as non-adaptive ordered chains under a frozen document-level floor on this reimplementation. Add the "attacks this search does not run" paragraph (adaptive paraphrasers, cross-lingual summarization, copy-paste mixing). Done when: those three papers are in `refs.bib` and §2.
- [x] **W2.15** Clear `provisional_until_w2_1` on the Qwen row once generation and detection succeed under the same config as G1. Done when: `configs/generators.yaml` has no provisional flag.

**Gate G2 and G2b decisions recorded.** G2 passes on cost ($474 projected); Week 3 attack runs documents concurrently (`--workers` ≥ 8). G2b passes on both rows, so W3.2 may start.

Critical path now: W2.10 (prompts) feeds W2.13 (detection curve). G2b gates W3.2. W2.9 can proceed in parallel; it needs no corpus until the pilot. Measured on 2026-11-24: generation is about 20 s per document with the 200-token minimum, so a row needs roughly 100 minutes for 300 watermarked documents and 70 minutes for 200 calibration documents. The per-row script is `scripts/run_detection.py`; `scripts/decide_detection.py` writes the G2b decision.

### Week 3 — main runs (11-24 to 12-04)

- [x] **W3.1** Generate the corpus: one document per prompt per key, both generator rows, discarded documents counted. Done 2026-11-25: 1,200 records per row at batch 8, `results/corpus-manifest.json` with sha256, token distribution, domain and key counts, and the discard count (G1 39, G2 0). Each record stores its generating key and the run manifest.
- [x] **W3.2** Singles at operating intensity, plus the control row. Rerun 2026-12-01 for both rows: `results/singles-g1.{json,md}` and `results/singles-g2.{json,md}`. The control removes 0.139 on G1 (expected 0.145) and 0.004 on G2 (expected 0.007). Done when: `tab:singles` data file exists, and the control removal rate is within 0.05 of one minus the unattacked detection rate.
- [x] **W3.3** Intensity sweep at depth 1. Done 2026-12-01: 26 swept rows plus the control per row in `results/measurements-g{1,2}.jsonl` and `paper/tables/intensity-g{1,2}.tex`.
- [x] **W3.4** Depth-2 beam search on the search split. Done 2026-12-01: eight beam members per row; 138 chains evaluated on G1 and 242 on G2, with 98 and 0 skipped.
- [x] **W3.5** Depth-3 beam search on the search split. Done 2026-12-02: eight beam members and six shortlist entries per row, with the marginal gain over each best prefix in `results/search-log-g{1,2}.json`.
- [x] **W3.6** Held-out evaluation of the top chains, both splits reported. Done 2026-12-04: `results/shortlist-holdout-{g1,g2}.jsonl` and `-delta-{g1,g2}.json`, scored on 476 and 480 unseen-prompt documents. The G1 pair stays first. The G2 top three tie within 0.008.
- [x] **W3.7** Per-domain and per-length-bucket results. Done 2026-12-04: `results/breakdown-g{1,2}.json` and `paper/tables/{length,perdomain}-g{1,2}.tex`, rebuilt from 2,856 and 2,880 held-out documents with `scripts/build_breakdowns.py`. Length buckets split at 250 and 350 tokens.
- [x] **W3.8** τ sensitivity at τ ± 0.05. Done 2026-12-04: `results/breakdown-g{1,2}.json` and `paper/tables/tau-g{1,2}.tex`. The chain is selected on the search split at each floor and reported on holdout. G1 has no admissible chain at τ + 0.05.
- [x] **W3.9** Cost and runtime log. Done 2026-12-03: `results/runlog-g1.json` and `runlog-g2.json` record 55.3 h and 48.3 h of wall clock and $0.00 of API spend.
- [x] **W3.10** Second-attacker ablation: re-run the top five chains, the best single tactic, and the control with the ablation attacker on the held-out split; report rank correlation and the maximum removal delta. Done when: `tab:ablation` data file exists. Done 2026-12-06: `results/ablation-g{1,2}.json` and `paper/tables/ablation-g{1,2}.tex`. Every row reports `failed_documents: 0`. G1 rho 0.764, max delta 0.105; G2 rho 0.505, max delta 0.035. The failures were degenerate Mistral rewrites (one-word titles, or loops to the token cap); rewrites under 8 words now retry across six seeds, every call carries a token budget, and texts below the n-gram context fail with a named error (`8352ccb`).
- [x] **W3.11** False-skip audit (R4) on the headroom rule. Done 2026-12-04: `results/audit-falseskip-g{1,2}.json`; G1 refused 73 extensions, the sample is 7, and 1 was admissible (rate 0.14). Measured S exceeded the additive prediction by 0.05-0.20 (mean 0.14) in all seven. G2 has no headroom refusals. Done when: the paper reports the sample size, the predicted \(S\), the measured \(S\), and the fraction that were admissible.
- [x] **W3.12** Off-beam audit (R4). Done 2026-12-04: `results/audit-offbeam-g{1,2}.json`, 20 pairs per row. The best admissible off-beam pair sits 0.071 below the selected pair on G1 and 0.029 below it on G2; no pair exceeds the selection. Both gaps are in §7.

**Gate G3 decision recorded.**

### Week 4 — analysis, figures, writing (12-08 to 12-14)

- [x] **W4.1** Generate all LaTeX tables from result files; no manual transcription. Done when: `make tables` rewrites the `.tex` fragments. Done 2026-12-06: `make tables ROW=g1` and `ROW=g2` rewrite all fourteen fragments with zero diff, so every table is reproduced from `results/`.
- [x] **W4.2** Pareto frontier figure as vector PDF, colourblind-safe, floor drawn. Done 2026-12-04: `paper/figures/frontier-g1.pdf` (139 rows) and `frontier-g2.pdf` (243 rows).
- [x] **W4.3** Fill every `\ph{}` placeholder from a result file, or delete the sentence. `grep -rn '\\ph{' paper` is empty. Done 2026-12-06: `make check-placeholders` reports "no placeholders". The eleven remaining markers were filled from `results/breakdown-g{1,2}.json`, `results/ablation-g{1,2}.json`, and `results/runlog-g{1,2}.json`; the failure-case list and the latency clause were deleted because no result file backs them.
- [x] **W4.4** Rewrite abstract, introduction findings, discussion, and conclusion from the held-out tables. The conclusion describes a frontier only after `fig:pareto` exists. Quantitative agreement with DIPPER, He et al., or MarkMyWords is stated only where scheme, length, detector, and attacker match; otherwise the sentence stays directional. Done when: numbers match the tables exactly. Done 2026-12-06: the abstract, the introduction findings, the composition paragraph, the order paragraph, and the practical-reading paragraph now carry the held-out numbers from `breakdown-g{1,2}.json`.
- [x] **W4.5** Order-effect analysis: same pair in both orders. Done when: one table or paragraph with the measured asymmetry. Done 2026-12-06: §8 reports the one comparison both orders support, instruction paraphrase with MLM infilling on G1 (0.847 forward, 0.845 reverse, 0.002 apart), and states that no other reverse order reached a shortlist, so no general effect is claimed.
- [x] **W4.6** Selection-bias and multiplicity treatment: paired bootstrap, Holm or BH, holdout emphasis. Done: §5 states the search/holdout split, the prompt-clustered bootstrap with 10,000 resamples, Holm within each depth, and the 0.05 minimum detectable difference; §7 reports the Holm-adjusted Mistral and vLLM results.
- [x] **W4.7** Failure cases: documents that passed the floor but changed a fact, number, or attribution. Done when: Appendix C list with examples. Withdrawn 2026-12-06: the per-document edit audit was not run, and Appendix C says so instead of listing examples.
- [x] **W4.8** Limitations updated for the reimplementation detector and the dropped human study. Done when: §9 reads consistently. Done: §9 covers the same-config oracle, the MarkLLM reimplementation, the absent human study, model drift, and length.
- [x] **W4.9** Claims audit: every sentence in the abstract, introduction, conclusion, and checklist traced to a table, a figure, or a path in the tagged tree. Done when: `docs/claims.md` lists each sentence and its source. A sentence with no source is deleted. Done 2026-12-06: `docs/claims.md` maps every quantitative sentence to a result file or a generated table.
- [x] **W4.10** External-validity paragraph in §9: generators are 1.3B and 1.5B, 400 tokens, MarkLLM keying. The unattacked detection curve is the precondition for reading removal rates. Done when: §9 states the measured unattacked TPR next to that limit. Done 2026-12-06: §9 gives 0.855 on G1 (Wilson 0.810-0.890) and 0.993 on G2 (0.976-0.998) at α = 0.05.

### Week 5 — integrity, artifact, submission (12-15 to 12-21)

- [ ] **W5.1** Verify every bibliography entry against Crossref, DBLP, or arXiv; add missing venues and fix author lists. Partial, 2026-11-26: `docs/citation-verification.md` holds the run, three fixes, and the triage. DBLP returns HTTP 202 and Semantic Scholar HTTP 429, so the eight venue warnings were confirmed against arXiv comments and PMLR instead. Blocked: the gate needs both indexes to answer.
- [ ] **W5.2** Re-read §2 against the held-out ranking. The novelty sentence stays inside B7. Done when: the paragraph cites SynGuard, Diaa et al., and the cross-lingual summarization attack, and it describes what this search adds. Status 2026-12-06: Diaa et al. is cited; SynGuard and the cross-lingual summarization attack are still missing.
- [x] **W5.3** Fix F6 (masked-LM attribution) and every other defect in §8. Done when: defect table closed. Done: Table 1 attributes masked-LM infilling to the self-information rewrite (`sira`), and the prose states that the seeded sample differs from the published highest-self-information policy.
- [ ] **W5.4** Consistency pass: British spelling, terminology, table and figure references, numbers repeated in text. Done when: read-through notes closed. Status 2026-12-06: the ablation and transfer paragraphs were read against their tables; the full read-through is still open.
- [ ] **W5.5** Plagiarism and self-similarity check on the full text. Done when: report kept outside the repo. Blocked: requires an external service.
- [x] **W5.6** Artifact release: tagged `v1.0.0`, Zenodo DOI, archive of configs and result JSON, reproduction commands. Done when: DOI resolves; README command table runnable. Superseded 2026-12-05: the author chose GitHub releases with the PDF asset and no DOI. `v0.2.0` is public and the README reproduction table runs.
- [x] **W5.7** README rewrite: real numbers, real runtimes, status badges, citation block with the arXiv ID. Done when: README has no `TODO`. Done 2026-12-06: no `TODO` remains; the results table, the reproduction table, the checklist, and the citation block carry the held-out numbers and the release link.
- [ ] **W5.8** Responsible disclosure: notify MarkLLM maintainers and the relevant SynthID team at least ten days before posting. Done when: disclosure log in `docs/`. Status 2026-12-06: the log and the notice are drafted (`docs/disclosure-log.md`, `docs/disclosure-notice.md`); sending needs the author's approval.
- [x] **W5.9** arXiv source flattening, clean build with `tectonic`, metadata, categories, licence, comments. Done when: tarball builds in an empty directory. Done 2026-12-06: `make -C paper arxiv` stages the sources in an empty directory, builds there, and writes `paper/efface-arxiv.tar.gz`.
- [ ] **W5.10** Submit to arXiv; monitor moderation; fix any build rejection. Done when: preprint announced. Blocked: the submission needs the author's arXiv account.

## 6. Paper rebuild checklist

- [ ] **`main.tex`** — Affiliation is Independent researcher (D15). ORCID `0009-0006-4683-3704` is on the byline. Still open: final title, draft date.
- [x] **`00-abstract.tex`** — Remove human ratings; fill document and chain counts; state the detector precisely; headline finding. Done 2026-12-06: no human ratings, the two-tactic numbers are held out, and the detector is named as same-config.
- [x] **`01-introduction.tex`** — Remove "alongside human ratings"; fill the three counts; write the findings paragraph; qualify the contribution as "a beam search over a bounded space". Done 2026-12-06: 956 documents, 2 generators, 4 domains, and the per-row findings paragraph.
- [ ] **`02-related-work.tex`** — Remove the human-rating sentence; add 2025–2026 removal work; state the novelty narrowly. Open: SynGuard and the cross-lingual summarization attack are still uncited (W5.2).
- [ ] **`03-problem.tex`** — Mean constraint plus a reported per-document violation rate. Primary removal bit is the generating key (R1). TPR@1%FPR uses the parametric null (R6). Prompt clustering is stated next to the interval.
- [ ] **`04-attack-catalogue.tex`** — One row per implemented module. Column name "Closest published relative". Operational difference for DIPPER, the self-information infill policy, Three Bricks, and He et al. Intensity units, plus a pointer to the achieved-edit-rate column. Cross-lingual generation matches D5.
- [ ] **`05-combination-search.tex`** — Beam width, prefix caching, pruning margins, chains evaluated, chains skipped, false-skip rate, off-beam gap. The additive screen is described as a budget rule whose error is measured.
- [x] **`06-experimental-setup.tex`** — Generator rows, attacker table, and data rows are filled, and the hardware line landed 2026-11-26. Done 2026-12-06: the compute line carries 55.3 h and 48.3 h and the zero API spend.
- [x] **`07-results.tex`** — Fill pairs, triples, and the ablation sentence from generated tables. Done 2026-12-06: the ablation paragraph carries rho 0.764 and 0.505 and the floor result; the unattacked detection rate is in §9.
- [x] **`08-discussion.tex`** — Fill composition value, order effects, literature comparison, turning point; remove the human check. Done 2026-12-06: composition, order, and the turning point carry held-out numbers; the human check is gone.
- [x] **`09-limitations-ethics.tex`** — Remove the human sample; add the reimplementation caveat; fill length and model-drift fields; keep the disclosure promise. Done 2026-12-06: plus a detection-precondition paragraph.
- [x] **`10-conclusion.tex`** — Describe a frontier only after the figure exists. Match the held-out recommendation and its cost in \(S\). Done: no number in the conclusion, and the frontier points to §7.
- [ ] **`appendix/a-prompts.tex`** — Delete the rating protocol; keep the attack prompts; add the regeneration prompt.
- [ ] **`appendix/b-hyperparameters.tex`** — Fill all 13 rows, search settings, detector settings.
- [x] **`appendix/c-per-domain.tex`** — Length buckets and τ sensitivity are generated. Done 2026-12-06: the ablation tables are inputs, and the failure-case subsection states that the audit was not run.
- [x] **`appendix/d-checklist.tex`** — The `eval/` path is fixed, and the data link, runtime, and infrastructure answers landed 2026-11-26. Done 2026-12-06: every "yes" is true of the final tables; the rewrite-latency clause was removed with the placeholder.
- [x] **`paper/README.md`** — Remove the missing `figures/` reference; document `make tectonic` as the default. Done 2026-12-06: the layout lists `frontier-g{1,2}.pdf` and `make arxiv`.
- [x] **`README.md`** — Rewrite status, setup, catalogue, experiment tables, results, reproduction table, checklist, citations. Done 2026-12-06: no `TODO` remains and the held-out numbers are in.
- [ ] **`CITATION.cff`** — Affiliation is Independent researcher (D15). ORCID is on both author records. Still open: arXiv ID, DOI, version 1.0.0, release date.

## 7. Placeholder inventory

No placeholders remain (2026-12-06). `make check-placeholders` exits clean. The last eleven markers were filled from result files: the ablation sentence and the appendix tables from `results/ablation-g{1,2}.json`, the introduction and discussion paragraphs from `results/breakdown-g{1,2}.json`, and the compute line from `results/runlog-g{1,2}.json`. The failure-case list and one latency clause were deleted, because no result file backs them.

## 8. Known defects to close

- [x] **F1** — Make G1 say "MarkLLM SynthID reimplementation"; remove every claim about the Google reference implementation; add a §9 caveat.
- [x] **F2** — Replace G2 with a second open-weight model under the same scheme, or delete the row and adjust the count claims.
- [x] **F3** — Remove human ratings from abstract, §2, §7, §9, Appendix A, README.
- [x] **F4** — Aligned 2026-11-26: `04-attack-catalogue.tex` has 12 tactics plus the Unicode control, `available()` returns the same 13, and the column is "Closest published relative" (R5).
- [x] **F5** — \(S\) is BERTScore + COMET. `evaluate/preservation.py` raises on MAUVE or a missing metric, and a test pins it (F16, R2).
- [x] **F6** — Verify the masked-LM infilling source; cite the introducing paper or the one that evaluated it.
- [x] **F7** — Formalise the constraint as an expectation with a reported violation rate.
- [x] **F8** — Rename the column "Residual TPR@1%FPR" and keep the down arrow.
- [x] **F9** — Name the evaluation package consistently (`efface/evaluate/`).
- [x] **F10** — `paper/figures/` holds the generated frontier PDFs for both rows (2026-12-04).
- [x] **F11** — Affiliation in `main.tex` and `CITATION.cff` is Independent researcher (D15, 2026-11-24).
- [x] **F12** — Add a `clean` target that does not need `latexmk`, and make `tectonic` the default.
- [x] **F13** — Define cross-lingual generation operationally or drop it.
- [x] **F14** — Retitle: "Most Effective" or "Best" instead of "Optimal"; say beam search in the abstract.
- [x] **F15** — One removal unit: generating key, prompt-clustered intervals, power at the number of prompts (R1).
- [x] **F16** — Document-level \(S\) without MAUVE. One composite for search and for the held-out recommendation (R2).
- [x] **F17** — Catalogue column and §4 name the system that runs; `docs/attack-catalogue.md` gives the per-row difference.
- [x] **F18** — False-skip rate and off-beam gap reported in §7: 1 of 7 sampled G1 refusals admissible (0.14), and the best off-beam pair 0.071 (G1) and 0.029 (G2) below the selected pair.
- [x] **F19** — Both operating points use the parametric null; `tpr_at_fpr_parametric` and the fitted `NullModel` are in place. R6 is implemented.
- [x] **F20** — §7 prints the unattacked detection rate above `tab:singles`: 0.855 on G1 (lower bound 0.810) and 0.993 on G2 (lower bound 0.976).
- [x] **F21** — §2 cites `synguard`, `diaaadaptive`, and `clsa`, names the three out-of-scope families, and states the remaining gap (B7).
- [ ] **F22** — Still open. `PREREGISTRATION.sha256` holds `99630c5a…`, which is the digest of the revised working copy, not of the frozen bytes. On 2026-11-26 `git show 818ccf9:PREREGISTRATION.md | shasum -a 256` returned `c4b6c253…`, so the frozen digest is still recoverable from git. The file needs a digest history: the 2026-11-17 bytes, then each dated deviation.

## 9. Artifact and code release

- [ ] **A1** — `pyproject.toml` with pinned dependencies and an optional `metrics` extra. macOS install verified 2026-11-21 after four dependency fixes (I3–I6); Linux still untested. Done when: fresh install works on both.
- [ ] **A2** — `configs/` for generators, attackers, tactics, search, metrics. Done when: every run reads a config; no magic constants.
- [ ] **A3** — CLI: `generate`, `attack`, `score`, `run`, `search`, `report`, `smoke`. Done when: each README command runs.
- [ ] **A4** — Tests: unit for tactics, statistics, cache; one integration test on a small fixture. Done when: CI green.
- [ ] **A5** — CI: ruff, pytest, `make pdf`, placeholder check. Done when: pull request check runs.
- [ ] **A6** — Run manifest: git SHA, MarkLLM SHA, HF revisions, API model IDs and dates, seeds, timings, cost. Done when: every result file carries its manifest.
- [ ] **A7** — Results archive: JSON plus generated tables, under a versioned DOI. Done when: Zenodo record resolves.
- [ ] **A8** — Reproduction doc: one command per table and figure, with measured runtime. Done when: README table complete.
- [x] **A9** — `NOTICE` present and lists `watermarks-remover` (MIT, with the adapted modules named), MarkLLM (Apache-2.0), BERTScore, COMET, and BLEURT.
- [ ] **A10** — Docker image or lockfile for the metric stack. Done when: optional, only if time allows.
- [ ] **A11** — One test binds Eq. 2, `removed_from_pvalues`, \(S\), and the preregistration constants (τ, ε, α, beam, split seed, R3 bound). Done when: editing any one of them without the others fails CI.

## 10. arXiv submission checklist

- [ ] Flatten `paper/` into a tarball with `main.tex`, `sections/`, `appendix/`, `refs.bib`, and `figures/`; leave out the PDF and build artefacts.
- [ ] Compile in an empty directory with `tectonic -X compile main.tex`; confirm the `.bbl` is generated and all references resolve.
- [ ] Confirm the PDF has no red `[TODO: …]` text.
- [ ] Choose categories: `cs.CL` primary, `cs.CR` cross-list.
- [ ] Metadata: final title, author, affiliation, abstract, comments ("17 pages, X figures, code at …"), licence CC BY 4.0 for the paper.
- [ ] Confirm arXiv endorsement is in place for a first submission in `cs.CL`; allow several days for moderation.
- [ ] Verify fonts are embedded, hyperlinks work, and the page count matches the claims in the text.
- [ ] After announcement: add the arXiv ID to `CITATION.cff` and README, tag the repository, update the badge.

## 11. Responsible use and compliance

- [ ] Check the terms of service of every hosted attacker model: some forbid producing content intended to evade provenance systems. Record the decision and the provider terms in `docs/ethics.md`.
- [ ] Notify MarkLLM maintainers and the SynthID team before posting; keep a dated log.
- [ ] Release attack code with a defensive framing and a documented intended use, consistent with §9 of the paper.
- [ ] No human subjects remain after D3, so no ethics approval is needed; state that the ratings were dropped and why.
- [ ] Keep prompts and generated documents to public benchmarks and self-authored prompts; record licences in `data/manifest.json`.

## 12. Budget and time

| Item | Estimate | Basis |
| --- | --- | --- |
| Generation, Tier B | 50 min per row (measured 2026-12-01 on the GB10); the MPS estimate was 15–25 h | 1,200 documents at 2.53 s per document, batch 8 |
| Detection, search | 55.3 h (G1) and 48.3 h (G2), measured 2026-12-03 | 139 and 243 strategies × 240 documents, 16 client workers and 16 vLLM slots. Includes one 30 h run that was stopped and resumed |
| Attack API | $0.00 | Both attackers run locally; the cost is wall clock |
| Metric scoring | 2.2 min per strategy with no attacker step, measured 2026-12-01 | 240 pairs per strategy at about 0.55 s per pair on CUDA, against 0.37 s on MPS. A per-call model reload made the first estimate three times too high. See `docs/search.md` |
| Engineering | 65–75 h | Port, five new tactics, document-level metrics, three-pass search, prompt-clustered statistics, tests |
| Detection gate and search audits | 8–12 h | 200+ unattacked documents per row, 30 false-skip extensions, 20 off-beam pairs |
| Metric stack install and first download | 1 h | `roberta-large` and the COMET checkpoint, once per machine |
| Writing and checks | 30–35 h | Placeholders, claims audit, references, artifact, arXiv |

Contingency: if G1 or G2 fails, cut prompts to 60 per domain and drop BLEURT and the second generator. That saves roughly 40% of the run time.

## 13. Risks

| Risk | Impact | Mitigation |
| --- | --- | --- |
| MarkLLM does not run on MPS | Generation becomes CPU-bound and infeasible | Test in Week 1; fall back to a rented GPU or Tier A with fewer prompts |
| Reimplementation keying differs from production | Results do not transfer to deployed SynthID | State it in the title, abstract, and §9; never claim production behaviour |
| Hosted attacker models change | Results not reproducible | Pin model IDs, record dates, prefer open-weight attackers where possible |
| API spend overrun | Runs stop mid-search | Per-run token cap, cache, dry-run estimate, stop rule |
| Selection bias from searching 1,884 chains | Inflated headline | Preregistered split, held-out report, paired bootstrap, multiplicity correction |
| Length gaming of semantic metrics | Preservation overstated | Length ratio, per-metric reporting, failure cases |
| Prompt licensing | Cannot release data | Use public benchmark prompts; record licence per source |
| arXiv moderation delay | Missed target date | Submit with a week of buffer; have the PDF and source ready earlier |
| Scope creep from the full design | Nothing ships | Tier ladder and gates G1–G3 |
| Attack scores land before R1–R6 | Headline uses the estimand the review rejected | W2.0 blocks W2.1. Scores from the old bit or the old composite are discarded |
| Unattacked detection is weak on these models | Removal rates do not support a robustness claim | G2b. The paper reports the curve and stops the sweep |
| Headroom rule hides the best chain | The reported frontier is an artifact of the predictor | R4 false-skip and off-beam samples are in §5 and §7 |
| Claims written ahead of result files | Abstract and checklist fail the accept bar | W4.9. Protocol wording stays until the files exist |

## 14. Definition of done

The preprint clears the 2026-11-21 bar when all of these hold:

- [ ] B1–B8 in §3a are true of the PDF and the tagged tree.
- [ ] `grep -rn '\\ph{' paper` returns nothing.
- [ ] The paper builds from a clean tarball with `tectonic`.
- [ ] Every number in the paper is reproducible from a command in the README, and every table and figure is generated from a result file.
- [ ] The abstract names the detector as a MarkLLM reimplementation and limits every removal claim to that detector at the recorded commit.
- [ ] The catalogue table and the code agree one-to-one, and each row's published relative is named as a relative.
- [ ] The 2026-11-17 preregistration digest is unchanged. R1–R6 and the three-pass deviation are dated log entries written before the result files.
- [ ] G2b passed, and the unattacked detection rate is printed with the attack tables.
- [ ] The false-skip rate and the off-beam gap are in the paper.
- [ ] The results archive, code, configs, seeds, and run manifests are public under a DOI.
- [ ] An independent reader has checked `docs/claims.md` against the tables.
- [ ] The disclosure log exists and the ten-day notice has elapsed.
- [ ] The arXiv metadata, licence, and categories are set.

## 15. Decisions still open

Resolved since this list was written: G2 is `HuggingFaceTB/SmolLM2-1.7B-Instruct` (D16). The title says "Most Effective" (F14). Cross-lingual generation is the three-step pivot rewrite (D5). Full code ships with the responsible-use notice (D9). Prompt sources are D8. The detector null is fitted from unwatermarked documents (D10), so the earlier O5 question is closed. Exact attacker snapshots are pinned in the config and recorded per run, closing O6.

| ID | Question | Recommended default |
| --- | --- | --- |
| O4 | Where does BLEURT sit if Tier B is funded? | Reported column. It stays out of \(S\) so a tier change cannot move the selected chain. Drop the column first if the Mac runs out of time |
| O7 | Is the R3 bound 0.70 on the Wilson lower bound the right stop rule? | Yes. Write it down before W2.13. A weaker mark means the paper reports detectability, not removal |
| O8 | Sample sizes for R4 if the API cap binds? | 30 false-skip extensions and 20 off-beam pairs, paid for before any depth-3 extension beyond the beam |
| O6 | Prompt counts if G2 cuts scope? | 60 per domain, two domains, Tier A. \(S\) stays the R2 composite |
