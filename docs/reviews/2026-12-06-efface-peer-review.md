# Review: EFFACE — The Removal–Preservation Frontier of SynthID-Text

Reviewed at commit `5b8ed76`, clean tree. Review date: 2026-12-06.

## 1. Summary of the submission

The paper treats watermark removal as a constrained optimisation. An attacker picks an ordered chain of at most three meaning-preserving transformations. The chain maximises the share of documents whose mark the detector no longer finds. The constraint is a semantic floor on a mean preservation score built from BERTScore and COMET. The authors define a catalogue of twelve tactics plus a control. They search it in three passes with a beam of width eight. They report the selected chains on a held-out split of 956 documents. The documents come from two small generators (OPT-1.3B and SmolLM2-1.7B) and four domains, under a MarkLLM SynthID reimplementation. The headline result is that a pair removes 0.878 on G1 and 0.917 on G2, at preservation 0.812 and 0.858. A third step does not pay. A transfer check repeats four cells on vLLM Gumbel-max and Mistral keyring watermarks. An ablation repeats seven chains with a second attacker.

## 2. Verdict on each headline claim

| Claim | Verdict | Evidence |
| --- | --- | --- |
| Two-tactic chains take out 0.88 to 0.92 of marks, at S 0.81 to 0.86 | supported with a caveat | The range spans two generators. It is 0.878 on G1 and 0.917 on G2. |
| Removal rises with chain depth in all three arms | not supported as worded | SynthID ties at 0.916 and vLLM ties at 0.892 between pair and triple. |
| The single-to-pair step is significant in one arm and marginal in a second | supported | Mistral p < 0.001. vLLM p = 0.040, Holm 0.079. |
| The three-cell ranking is descriptive | supported | §7.7 states the limit correctly. |
| Removal is measured at a corpus-level true-positive rate | supported with a caveat | The columns exist. The G1 residual is 0.061, six times the nominal 1% rate. |
| The catalogue, the search and the harness are released | supported | `src/efface/`, `configs/`, `scripts/`. |

## 3. Strengths

1. **The protocol is registered and the deviations are dated.** `PREREGISTRATION.md` holds a frozen hash and a table of every change, each with a reason and a statement of what it does not touch. This is rare in this literature and it strengthens every number in the paper.
2. **The search measures its own error.** §7.5 reports a false-skip rate for the headroom rule and a removal gap for the chains the beam left unextended. Most search papers report a budget and never check it.
3. **The scope language is unusually careful.** §8 separates statistical, operational and scheme-independent claims. §9 names the same-config oracle and the reimplementation as the main limits. The paper does not claim that a deployed detector would fail.
4. **The evidence base is broad for one study.** Two generators, four domains, three keys per prompt, prompt-clustered intervals, a second attacker and a three-scheme transfer check. The per-document accounting is present in the artifact.

## 4. Weaknesses

### W1. The reported optimum is not the optimum of the stated problem

Equation 2 constrains the mean score to S ≥ τ = 0.80. §3 repeats that a chain below τ is inadmissible. §7.1 then discloses that the search admits S ≥ τ − ε = 0.78, and §7.6 calls 0.78 "the admissible floor". The two constraints are not the same, and the difference matters here. The G1 recommendation was selected at search-split S = 0.798, so it enters only through the slack. The paper does not print that score.

The same section then reports the G1 chains with S 0.788 as admissible while §3 calls such a chain inadmissible "whatever its removal rate". A reader cannot tell which rule governs.

A second case is visible on G2. The held-out leader is `document_rewrite 0.5 + discourse paraphrase`, at 0.925 removal and S 0.856, above τ. The paper recommends `cross-lingual generation + document rewrite` at 0.917. §1 and §8 call that chain "the best pair". The G2 pair table ranks the 0.925 chain first, and two of the four per-domain G2 cells select it. The recommendation is the search-split argmax (0.954 against 0.946), which §5 does state as the rule. §7.5 does not, because it defines the recommendation as the held-out frontier point with the highest removal.

*Why it matters:* a reader who applies the paper's objective to its own table gets a different answer. The paper does not say why.

*Fix:* put ε into Equation 2 or drop the tolerance. State the search-split rule in §7.5. Replace "the best pair" with "the pair selected on the search split", and note that the 0.008 gap sits below the minimum detectable difference.

### W2. The floor binds on the mean, and a third of G1 documents fail it

For the recommended chains, 31.5% of held-out G1 documents and 9.2% of held-out G2 documents fall below τ = 0.80. At τ = 0.75 the G1 share is 16.0%. §3, §7.1 and §9 all promise to report this fraction for every recommendation. No table carries it, and §9 also promises the distribution of per-document scores and a flag on the lower tail.

A mean constraint lets a chain with a heavy lower tail pass as admissible. On G1 the recommended pair is exactly that chain.

*Fix:* add the column to the pair and triple tables, and add one sentence on what a mean constraint hides.

### W3. The split arithmetic and one label do not match the data

§6 states that the 60/40 split leaves 1,200 documents for the search and 800 for the held-out report, per generator row. Each row holds 1,200 documents in total. The held-out breakdown files hold 476 (G1) and 480 (G2), so the search holds 724 and 720. The introduction's 956 held-out documents agrees with the files and not with §6.

The power paragraph then sizes the document-level Wilson interval on 800 documents. That count does not exist in either row. §7.2 also reports the unattacked detection rate "on the search split" with 296 documents. The detection report shows 300 generated and 296 scored on a separate check corpus, so the label is wrong even though the number is right.

*Fix:* state 720 and 480 per row, size the interval on 480, and relabel the gate.

### W4. The transfer counters and two sentences do not match the data

Three points, in order of weight.

1. `scored + failed_documents` exceeds `n_documents` in four cells: SynthID pair and triple (239 + 2), Mistral single (192 + 20), Mistral pair and triple (192 + 1). The lower-bound argument in §7.7 depends on this accounting, and the counters need a definition.
2. "Removal rises with chain depth in every arm" is false at the third step in two arms. SynthID holds 0.916 at both pair and triple, and vLLM holds 0.892.
3. "The Mistral arm separates the single, the pair, and the triple" is contradicted two sentences later by p = 0.500 for the pair against the triple.

*Fix:* reconcile the counters, and reword (2) and (3) to match the statistics.

### W5. Promised metrics and preregistered outcomes are missing

§7.1 and §9 say BLEURT, MAUVE and the achieved edit rate are reported beside S. No table carries them. The tables hold removal, S or COMET, length ratio and residual TPR.

§6 promises the measured within-prompt correlation and any shortfall in power. Neither appears.

The preregistration fixes four hypotheses. The paper never reports their outcomes. H1 holds, since the singles span 0.143 to 0.845. H2 holds on G1 (0.069) and sits exactly on the boundary on G2 (0.050). H3 holds. H4 is null: the only reversed pair differs by 0.002, while §3 asserts "Order matters" as a premise for the ordered search.

*Fix:* add a per-metric appendix table (the breakdown files already carry `edit_rate`), remove the promise the design cannot keep, and add a four-row hypothesis table. Mark H4 as unsupported.

### W6. The scope claims outrun the evidence

The abstract and §1 speak for "the SynthID-Text class" and for marks deployed at Gemini and Claude. Every measurement uses 1.3B and 1.7B generators under a research reimplementation. Every attack is a prompted proxy: no DIPPER model, no Three Bricks model and no published attack system runs. The catalogue table says this in a caption. The abstract does not. The transfer check helps, but it repeats four cells on one prompt set.

*Fix:* condition the abstract on prompted open-weight rewriters and small generators. Name what would raise confidence: one published attack system and one generator at deployment scale.

## 5. Questions for the authors

1. Which constraint governed selection, τ or τ − ε, and why does Equation 2 carry neither ε nor the tolerance?
2. If the recommendation follows the search-split argmax, why does §7.5 define it as the held-out frontier point with the highest removal?
3. What is the distribution of per-document S behind the reported means, and how heavy is the lower tail on G1?
4. How was the null fitted, on which documents, and does the 1% threshold survive a split-half check between the calibration set and the scored set?
5. Why do `scored` and `failed_documents` not sum to `n_documents` in four transfer cells?
6. Why does the abstract say removal rises with depth when two arms tie at depth three?
7. Which published attack would move the frontier most, and what stopped the authors from running it?
8. Are H1 to H4 supported, and where is that stated?

## 6. Minor issues

1. The paragraph "Attacks this search does not run" appears in §2 and in §4 with near-identical text. Keep one and cross-reference.
2. The singles table caption names no split. Its 0.845 for instruction paraphrase is the search split, while §1 reports 0.809 held-out. A reader sees a contradiction.
3. The abstract range "0.88 to 0.92" reads as one population. Name G1 and G2.
4. The transfer table caption says 240 documents per cell. The SynthID arm holds 239.
5. At τ + 0.05 the G1 table reports no admissible chain. One sentence would show the reader that the G1 frontier is thin.
6. §3 asserts that order matters, while the paper reports no order effect above the minimum detectable difference.
7. The per-domain G2 table selects the 0.925 chain in two domains. The text does not discuss why the global recommendation differs from the per-domain one.

## 7. Reproducibility and artifact

The artifact is strong for a preprint. `data/manifest.json` records the digest, the licence and the split of each prompt file. Model revisions sit in configs and in every run manifest. The tables regenerate from the measurement files. `make pdf` builds from source with no placeholders, and the figures regenerate from scripts.

The gaps are the ones above. The reported metrics are a subset of the promised ones. The null fit is not reproducible from the paper alone, because the calibration documents are not identified separately.

## 8. Ethics and dual use

The paper discloses a competing interest, since the author maintains the removal tool that shares this code. That disclosure is clear and should stay.

The rest needs one more paragraph. The paper releases a complete removal harness for marks now deployed at Gemini and Claude. §9 says the results are reported "at a level that supports defence", but the paper contains no defence analysis. The reader gets the attack cost and not the defence cost. A short subsection would close the gap. Name the detector-side change that raises the attacker's cost most: aggregation over longer spans, key rotation, or retrieval against stored generations. Say what the frontier implies for each. If the authors prefer not to speculate, a release-scope statement would still help.

## 9. Scores and recommendation

| Item | Score | Reason |
| --- | --- | --- |
| Soundness | 3 / 4 | The selection rule is reported three ways, and the constraint that ran differs from the constraint stated. No result is invalidated. |
| Presentation | 3 / 4 | Clear structure and honest prose, held back by internal inconsistencies in §6, §7.5 and §7.7. |
| Contribution | 3 / 4 | The first preregistered search over removal chains, with audits of the search itself. The novelty is moderate and the settings are small. |
| Confidence | 4 / 5 | The methods and the artifact are fully visible. The statistical points rest on the reported files. |

**Recommendation: major revision.** None of the weaknesses threatens the central finding that a pair beats a single and a triple does not. All of them are fixable by reporting, with one extra analysis for the null calibration. I would support the paper at a venue after the revision.

## Appendix A. Evidence

Output of `python3 docs/reviews/audit.py .`, saved as `docs/reviews/evidence-2026-12-06.txt`:

```text
== corpora and splits
g1: corpus=1200 docs, held-out in breakdown=476, search=724, tau=0.8, epsilon=0.02
g2: corpus=1200 docs, held-out in breakdown=480, search=720, tau=0.8, epsilon=0.02

== detection gates
g1: generated=300 scored=296 tpr@a05=0.855 wilson=(0.810,0.890) calib=220 null_mean=0.5005 null_var_scale=0.2346
g2: generated=300 scored=300 tpr@a05=0.993 wilson=(0.976,0.998) calib=220 null_mean=0.5002 null_var_scale=0.2639

== selection: recommended vs best admissible chain
g1: recommended=instruction_paraphrase@1+synonym_substitution@0.4 rem=0.878 S=0.812 search_rem=0.908 search_S=0.798 below_floor=0.315
   argmax held-out under S>=0.8: instruction_paraphrase@1+synonym_substitution@0.4 rem=0.878 S=0.812
   argmax search under search_S>=0.8: mlm_infill@0.3+instruction_paraphrase@1 search_rem=0.866
   admissible held-out: 5/6 at tau, 6/6 at tau-eps
g2: recommended=crosslingual_generation@1+document_rewrite@0.5 rem=0.917 S=0.858 search_rem=0.954 search_S=0.854 below_floor=0.092
   argmax held-out under S>=0.8: document_rewrite@0.5+discourse_paraphrase@1 rem=0.925 S=0.856
   argmax search under search_S>=0.8: crosslingual_generation@1+document_rewrite@0.5 search_rem=0.954
   admissible held-out: 6/6 at tau, 6/6 at tau-eps

== ablation deltas
g1: rows=7 up=5 down=1 flat=1 max_abs=0.105 mistral_S_range=0.695-0.971
g2: rows=7 up=5 down=1 flat=1 max_abs=0.035 mistral_S_range=0.823-0.969

== transfer accounting
synthid          Control      rem=0.000 S=0.971 n=239 scored=239 failed=0
synthid          Best single  rem=0.891 S=0.876 n=239 scored=239 failed=0
synthid          Best pair    rem=0.916 S=0.840 n=239 scored=239 failed=2  <-- scored+failed != n
synthid          Best triple  rem=0.916 S=0.820 n=239 scored=239 failed=2  <-- scored+failed != n
vllm_gumbel      Control      rem=0.004 S=0.972 n=240 scored=240 failed=0
vllm_gumbel      Best single  rem=0.821 S=0.901 n=240 scored=240 failed=0
vllm_gumbel      Best pair    rem=0.892 S=0.875 n=240 scored=240 failed=0
vllm_gumbel      Best triple  rem=0.892 S=0.850 n=240 scored=240 failed=0
mistral_keyrings Control      rem=0.000 S=0.969 n=192 scored=174 failed=18
mistral_keyrings Best single  rem=0.797 S=0.914 n=192 scored=192 failed=20  <-- scored+failed != n
mistral_keyrings Best pair    rem=0.984 S=0.878 n=192 scored=192 failed=1  <-- scored+failed != n
mistral_keyrings Best triple  rem=0.995 S=0.847 n=192 scored=192 failed=1  <-- scored+failed != n
```

Supporting sources for the remaining numbers:

| Number | Source |
| --- | --- |
| 31.5% and 9.2% below τ | `below_floor_fraction` in `results/breakdown-g1.json` and `results/breakdown-g2.json` |
| 16.0% below τ = 0.75 | `tau_sensitivity[0]` in `results/breakdown-g1.json` |
| Residual TPR 0.061 and 0.019 | `tpr_at_fpr` in the recommended chain of each breakdown file |
| Control removal 0.139 | `paper/tables/intensity-g1.tex`, Unicode scrub row |
| Control removal 0.084 | `paper/tables/ablation-g1.tex`, Unicode scrub row |
| τ + 0.05 with no admissible chain | `paper/tables/tau-g1.tex` |
| Per-domain G2 choices | `paper/tables/perdomain-g2.tex` |

## Appendix B. Status of each finding

Fixed after the review at commit `5b8ed76`. Appendix A keeps the review-time audit output, so the transfer counter lines there still show the old accounting.

| Finding | Status | Where |
| --- | --- | --- |
| W1 | fixed | Eq. 2 carries τ − ε, §3 defines both constants, §7.5 states the search-split rule, §1 and §8 stop calling the G2 pair the best |
| W2 | fixed | `below_floor_fraction` is a column in the pair and triple tables, with the G1 share in §7 and §9 |
| W3 | fixed | §6 states 720 and 480 per row, sizes the Wilson interval on 480, and relabels the detection gate |
| W4 | fixed | the counters are defined in code and in the text, and the two sentences now match the statistics |
| W5 | fixed | BLEURT and MAUVE are reported as not measured, the unkept correlation promise is gone, and the hypotheses table records H1 to H4 |
| W6 | fixed | the abstract, §1 and a new §9 paragraph bound the scope to small open-weight generators and prompted rewriters |

Two findings were withdrawn after verification:

| Finding | Why it was withdrawn |
| --- | --- |
| The transfer intervals ignore prompt clustering | `n_prompts` equals `n_documents` in all twelve cells, so there is nothing to cluster. The Wilson interval holds. |
| The G1 null is miscalibrated | The split-half check gives a held-out false-positive rate of 0.045 on G1 and 0.018 on G2 at a nominal 5%. The fit transfers. The Unicode control tracks one minus the detection rate, which the paper already states. |
