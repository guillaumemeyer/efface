# Decision record

Status: provisional. The defaults from `PLAN.md` §15 are adopted so that Week 1
can proceed. Any change after 2026-11-23 is recorded here with a date and a
reason.

## D1 — Publication order

arXiv preprint first. A venue submission follows once the preprint is posted.
No venue template work is in scope for the five-week plan.

## D2 — Detector and scheme

The study uses the **MarkLLM SynthID reimplementation**, not the
`google-deepmind/synthid-text` reference implementation.

- MarkLLM implements the SynthID sampling-bias scheme with its own keying.
- Google retired SynthID text-watermark detection on its API in August 2026, so
  no vendor tier exists to verify against.
- Every claim in the paper is therefore about the MarkLLM scheme configuration,
  at the recorded commit, and not about the production SynthID-Text detector.
- Pinned commit: `0a4fe8c642b31b8a8c4993615b1c70a0c300d918`.

The MarkLLM commit is recorded in every run manifest. Its SynthID logits
processor requires `top_k <= 0`; with a positive `top_k` it returns a tensor of
the wrong width. Generation therefore uses `top_p` only.

## D3 — Human ratings dropped

No human evaluation. Preservation rests on BERTScore, COMET, MAUVE, and length
ratio at Tier A, with BLEURT added at Tier B. The limitations section says this
plainly. No ethics approval is needed because no human subjects are involved.

## D4 — Generator rows

| Row | Model | Scheme | Rationale |
| --- | --- | --- | --- |
| G1 | `facebook/opt-1.3b` | MarkLLM SynthID | Default model of the MarkLLM SynthID configuration; fits on MPS |
| G2 | `Qwen/Qwen2.5-1.5B-Instruct` | MarkLLM SynthID, same config | Second family, Apache-2.0, comparable size |

The hosted row is removed. A hosted model exposes no logits, so the
sampling-time scheme cannot be applied to it, and the vendor detector no longer
exists.

G2 is confirmed: `Qwen/Qwen2.5-1.5B-Instruct` generated and detected under the
same MarkLLM SynthID config in the Week 1 spike (`docs/perf.md`).

## D5 — Attack catalogue

Twelve removal tactics plus one control. No tactic is dropped at this stage.
The five tactics absent from `watermarks-remover` are implemented in Week 2.

**Cross-lingual generation** is defined operationally as follows, so that it is
a transformation of an existing document rather than a generation task:

1. Translate the source document into the pivot language.
2. Ask the attacker model to rewrite the translated document in the pivot
   language, preserving its claims.
3. Translate the result back into English.

This differs from single-pivot back-translation because step 2 generates new
wording in the pivot instead of translating the source word for word.

## D6 — Metrics and composite

| Metric | Role | Normalisation |
| --- | --- | --- |
| BERTScore-F1 | Selects: half of \(S\) | Already in `[0, 1]` |
| COMET | Selects: half of \(S\) | Clip to `[0, 1]` |
| BLEURT | Reported at Tier B | `(s + 1) / 2`, clipped to `[0, 1]` |
| MAUVE | Reported | Already in `[0, 1]`; a set divergence, so no per-document value |
| Length ratio | Reported | Attacked tokens over source tokens |

The selecting composite is \(S = \tfrac{1}{2}(\text{BERTScore-F1} + \text{COMET})\).
Only \(S\) defines τ and chooses the chain. BLEURT, MAUVE, and length ratio are
reported beside \(S\) and never enter the constraint, so the recommendation
does not move when a tier adds BLEURT. COMET is called with the source
document on the source side, the attacked document as the hypothesis, and the
watermarked source as the reference. The fraction of documents with \(S < \tau\)
is reported for every recommended chain.

## D7 — Preregistered settings

| Setting | Value |
| --- | --- |
| Semantic floor τ | 0.80 on the composite |
| Floor tolerance ε | 0.02 |
| Minimum detectable difference | 0.05 absolute removal rate |
| Beam width B | 8 |
| Maximum chain depth | 3 |
| Search/holdout split | 60/40 by document, seed 20261117 |
| Prompts per domain | 100 at Tier B |
| Watermark keys per prompt | 3 |
| Documents | One per prompt per key, each scored under its generating key |
| Intervals and bootstrap | Prompt-clustered |
| Stochastic repetitions | 3 seeds per document |
| Minimum document length | 150 tokens |
| Per-document α | 0.05 |
| Corpus operating point | TPR at 1% FPR |
| Multiplicity | Holm within each depth |

τ is revised at most once, after the Week 2 pilot and before the main sweep. A
revision is recorded in `PREREGISTRATION.md` as a dated deviation.

On 2026-11-21 the chain search was refined into the three passes in
`paper/sections/05-combination-search.tex`: operating intensities from the
depth-1 map, a diverse beam, a headroom skip, an order screen of 57 pairs, and
a one-step intensity adjustment on the shortlist. The floor, the beam width,
the split, and the decision rule are unchanged. The deviation is recorded in
`PREREGISTRATION.md`.

## D8 — Prompt sources

Self-authored prompts for news writing, long-form question answering, and
creative writing, generated from a documented template and a public topic list.
The MarkMyWords tasks are loaded from the upstream release; prompts are
redistributed only if that project's licence allows it, otherwise the manifest
records the loader and checksum.

Self-authored prompts trade comparability for licence clarity. The limitations
section states this.

## D9 — Code release

The full attack catalogue and harness are released under MIT with a
responsible-use notice. The release ships no service and no vendor integration.

## D10 — Detector p-values

MarkLLM returns a mean normalised g-value and compares it with a fixed
threshold of 0.52. The paper's removal rule is defined at `alpha = 0.05`, so the
harness derives a p-value rather than reusing that threshold.

Under the unwatermarked null each g-value is Bernoulli(1/2), so the mean score
has expectation 0.5 and variance `1 / (4 * n_eff)`, where `n_eff` is the number
of unmasked positions times the depth. The earlier `1 / (12 * n_eff)` was the
variance of a continuous uniform draw and was corrected on 2026-11-21, before
any removal result existed.

**Calibration (2026-11-21).** A 60-document pilot on G1 found the analytic
model mis-centred and over-dispersed: the unwatermarked mean score was 0.4978
against the assumed 0.5, and the fitted variance scale was 0.0871 against the
assumed 0.25. The split-half holdout false-positive rate at α = 0.05 was 0.000
under the analytic null and 0.033 under the fitted null.
Reported p-values therefore use a `NullModel` fitted to unwatermarked documents
(`scripts/calibrate_null.py`), with the fit stored in every score record.
Details and numbers are in `docs/detector-calibration.md`. The analytic null is
the fallback when no calibration is supplied.

Both operating points use that null. The per-document removal test takes its
critical value from it, and the corpus TPR at 1% FPR takes its threshold from
the same distribution. The empirical 1% quantile of the calibration set is
reported as a diagnostic; 100 negatives cannot pin a 1% threshold. The
calibration set grows to at least 200 documents per row before the detection
gate is read (W2.13).

**Detection check before any attack table (added 2026-11-21).** On at least 200
watermarked documents of at least 150 tokens per generator row, the observed
detection rate at α = 0.05 must be at least 0.80 and its Wilson lower bound at
least 0.70. A row that misses stops its attack sweep.

## D16 — Local attackers, and the cache namespace

Added 2026-11-28, before any full sweep under the new models.

- **Search attacker:** `nvidia/Qwen3.6-35B-A3B-NVFP4`, served by vLLM on port
  8000. It carries every model-backed tactic and the intensity sweep.
- **Ablation attacker:** `mistralai/Mistral-Nemo-Instruct-2407`, served by vLLM
  on port 8001. It re-runs the shortlist on the held-out split.
- **Why a second family and not a second Qwen:** the ablation exists to test
  whether the ranking survives a different attacker. Two Qwen models would make
  the ablation a re-run. Mistral is the fourth family, after OPT, SmolLM2, and
  Qwen.
- **Thinking is off.** The Qwen request carries
  `chat_template_kwargs: {enable_thinking: false}`. Without it the text lands in
  `reasoning_content` and `content` is empty.
- **The cache key includes the attacker.** `cache_key` now hashes a `namespace`
  of `<model>@<snapshot>`. Before this change, a rerun under a new model would
  have returned the old model's text from `results/cache-<row>` and labelled it
  as the new model's. The default cache directory also carries the attacker id.
- **The G2 generator changed too.** G2 now generates with
  `HuggingFaceTB/SmolLM2-1.7B-Instruct` (family `smollm`), so the attacker no
  longer shares a family with either generator row. The G2 corpus, detection
  check, and null are regenerated. Before this change, G2 generated with a Qwen
  checkpoint and the attacker shared that family.
- **Prompt hardening.** Qwen3.6 answered a short passage with a list of
  alternatives. The rewrite prompts now say "Produce exactly one version … Do not
  add a preamble, a list, options, or an explanation." No tactic changed.

Open item: regenerate the G2 corpus under SmolLM2 and re-run the detection
check before any G2 attack table exists. It costs 7–22 h of generation.

## D13 — Per-document keys under MarkLLM SynthID

MarkLLM's SynthID keys the scheme from a fixed **array** of 30 integers in
`config/SynthID.json`, and uses the whole array on every generation. A
per-document key is therefore an array, not a scalar.

- The record's `key` is an integer id. The array is derived as
  `sha256("<key_seed>:<key>:<index>") mod 65536` for `index` in `0..29`.
- `key_seed` is `20261117`, fixed in `configs/generators.yaml` and repeated in
  the run manifest, which also records the derivation and the table size.
- The adapter builds one SynthID instance per key array and shares the model,
  so a run loads weights once.
- The detector must rebuild the array from the record's `key` and the
  manifest's `key_seed`; using a different array detects a different mark.

Verified on 2026-11-21: `facebook/opt-1.3b`, one prompt, keys 3, 42, and 1234
score 0.5674, 0.5394, and 0.5586, so the three arrays are distinct marks. The
keyed detection on the stored fixture is 0.5389 with 4,860 g-values.

The first implementation passed the array as a keyword to `SynthID.__init__`,
which drops `**kwargs`; every key then used the config file's fixed array and
produced identical scores. The adapter now builds `SynthIDConfig` with the
derived array and constructs the scheme from it.

## D14 — Documents are continuations, and generation has a floor

Added 2026-11-24, before any detection or attack result exists.

The stored document is the generated **continuation**, not the prompt plus the
continuation. MarkLLM's `generate_watermarked_text` returns the decoded prompt
followed by the completion; the adapter now decodes only the new tokens. Two
reasons:

- An attack applied to the stored text would rewrite the instruction that
  produced the document, so a tactic's effect would include a change of task.
- Detection counted prompt positions as unmasked g-values, which dilutes the
  watermark without adding signal.

Generation also takes `min_new_tokens = 200` (set in `configs/generators.yaml`
and recorded in every record's `decoding` block). Without it, roughly half of
the OPT-1.3b generations ended below the preregistered 150-token floor, which
would have left too few usable documents at Tier B. The 150-token filter stays
in place; it now discards only rare degenerate outputs.

`GenerationRequest` settings were also not reaching MarkLLM: the adapter set
attributes on the config, while MarkLLM reads `config.gen_kwargs`. All rows use
the same decoding, so no collected number changed, but the settings now go into
the dict MarkLLM reads.

## D12 — Estimand locks before the first attack score

Added 2026-11-21, before any removal result exists. These supersede the earlier
wording of D6 and D7 where the two differ, and they change no collected number
because none has been collected.

| ID | Lock |
| --- | --- |
| R1 | A document is generated under one key and scored under that key. It is removed when that p-value exceeds 0.05. Three keys produce three documents that share a prompt; intervals and the paired bootstrap resample prompts, and power is stated in prompts. All-three-keys-miss is a secondary table |
| R2 | \(S\), the selecting composite, is the mean of BERTScore-F1 and clipped COMET (D6). BLEURT, MAUVE, and length ratio are reported and stay out of τ |
| R3 | The detection check in D10 gates every attack table |
| R4 | The headroom rule and the beam are budget rules whose error is measured: 30 skipped extensions or 10% of refusals, whichever is smaller, plus 20 off-beam pairs. Both rates enter §5 and §7 |
| R5 | Catalogue rows name the closest published relative in the Source column and state their operational difference. Adaptive paraphrasers, cross-lingual summarization removal, and copy-paste mixing are listed as attacks the search does not run |
| R6 | Both operating points use the parametric null from D10; the empirical 1% quantile is a diagnostic |

## D15 — Author affiliation

Recorded 2026-11-24. The author is an independent researcher, with no
institutional affiliation. `paper/main.tex` and `CITATION.cff` say
"Independent researcher". The byline does not name an employer.

## Gate G1

**Pass**, 2026-11-17. Measured on the M5: 12–22 seconds per 400-token
document, 0.02–0.04 seconds per detection, 3.4 GB peak. Tier B is feasible.
Details in `docs/perf.md`.

## Gate G2

**Pass**, with one infrastructure condition, 2026-11-24. Pilot: 20 documents
(5 per domain, distinct prompts) on G1, three tactics, fitted null, the
then-current hosted attacker at `reasoning_effort: low`. These numbers belong to
that attacker; no run under the current attacker reproduces them.

| Tactic | Removal | Mean S | Below floor | s/doc |
| --- | --- | --- | --- | --- |
| instruction_paraphrase | 0.35 | 0.898 | 0.05 | 10.0 |
| backtranslate_single | 0.05 | 0.929 | 0.00 | 16.5 |
| typo_noise | 0.15 | 0.775 | 0.90 | 0.0 |

The first version of this table read 0.65, 0.95, and 0.85. The pilot script
stored `not is_removed` under the name `removed`, so its column was detection,
not removal. The rates above are recomputed from the stored p-values with the
correct sense; the cost and preservation columns were unaffected. The search
runner always used the correct sense, and its control row (0.024) matches one
minus the unattacked TPR.

- **Cost.** The per-document cost projected to the 315,000 node applications in
  `docs/budget.md` is **$474**, inside the $150–$500 estimate and the $600 cap.
  Prefix caching makes that an upper bound.
- **Throughput.** Sequential application at the measured rate is 1,158 hours.
  That exceeds the budget model, so Week 3 runs documents concurrently:
  `efface attack --workers` is implemented and one tactic instance is shared
  across threads. W3.4 does not start below 8 workers.
- **Floor.** `typo_noise` at its default intensity leaves 90% of documents
  below τ. Pass 1 will move it to a milder swept level or drop it from chains.
  τ and ε are unchanged.
- **Metric scope.** The pilot scores BERTScore, COMET, length ratio, and the
  achieved edit rate. MAUVE needs its subprocess wrapper and BLEURT is a Tier B
  column; both are filled with the W4.1 tables and do not enter S.

## D15 — Batched generation, one key per batch

Added 2026-11-24, after the W2 corpora were first generated. Documents are
generated in batches of eight that share one watermark key, because the SynthID
processor is per key. On the M5 this takes OPT-1.3b from 20.1 s to 6.0 s per
document and Qwen-1.5B from about 30 s to 12.4 s.

- The processor's state is reset once per batch, so every sequence starts from
  a zero context.
- Sequences in a batch share one RNG stream. A document's text is therefore a
  function of its batch position as well as its seed. The batch size and the
  corpus order are fixed by `configs/generators.yaml` and the prompt file, and
  the batch size is recorded in every record's manifest.
- Changing the batch size changes the corpus. A rerun must use the recorded
  size.

## Gate G2b

**Pass**, both rows, 2026-11-24. Unattacked detection at α = 0.05 under the
fitted null, before any attack table:

| Row | Model | Scored | Discarded | Calibration | TPR | Wilson | TPR@1%FPR | Cal. FPR@5% |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| G1 | `facebook/opt-1.3b` | 290 | 10 | 213 | 0.976 | 0.951–0.988 | 0.962 | 0.042 |
| G2 | `Qwen/Qwen2.5-1.5B-Instruct` | 300 | 0 | 220 | 1.000 | 0.987–1.000 | 1.000 | 0.045 |

Both rows clear the preregistered floors (observed 0.80, Wilson lower bound
0.70, 200 documents). The calibration false-positive rate at α = 0.05 is close
to nominal on both rows, so the fitted null is not over-dispersed at this
sample size. W3.2 may start on both rows; every attack table prints the row's
unattacked TPR beside it.

The G1 null fit is mean 0.4962 with variance scale 0.2048 on 213 documents,
against the analytic 0.5 and 0.25. The earlier 60-document pilot's scale of
0.0871 did not reproduce; the larger calibration set is the one in use.

## Ethics decisions (E1–E6)

Recorded in `docs/ethics.md` on 2026-11-17.

| ID | Decision | Consequence |
| --- | --- | --- |
| E1 | Both attackers are local open-weight checkpoints, with pinned revisions and thinking disabled | No study text leaves the machine; the fallback is a hosted API |
| E2 | MAUVE stays in the metric set as an optional GPLv3 extra, invoked as a subprocess | `mauve-text` is out of the `metrics` extra; the MIT core does not import it |
| E3 | Pre-publication notice period for maintainers (withdrawn 2026-12-06, see E7) | Superseded. The study reports a robustness measurement, not a vulnerability |
| E4 | Disclose the author's separate removal tool in the paper and README | Competing interest stated; EFFACE itself ships no service |
| E5 | Load MarkMyWords task text; do not redistribute it | The bundled text is third-party content; the manifest records the loader and checksums |
| E6 | Release code, configs, and aggregate results only | No attacked corpus, model weights, or hosted endpoint |

## D17 — Second-scheme transfer

The paper reports one scheme. §7.7 adds a transfer check on two further
schemes, plus a regenerated SynthID reference on the same prompt set.

- Cells: the four the G2 search selected, frozen in `configs/transfer.yaml`.
- Prompt set: 60 per domain from the `search` split, one key per document,
  240 documents per cell, 500 to 700 tokens per document.
- Reference: row `g5`, a copy of `g2` with one key and the higher length floor.
  The published G2 corpus and results are not recomputed.
- vLLM arm: Gumbel-max, one engine key (`42`), context width 3.
- Mistral arm: `mistral-small-2603`, temperature 1.0, top-p 1.0. At 0.7 / 0.9
  the vendor detector flagged 0 of 5 marked documents. The arm is compared by
  cell ordering, not by absolute removal.
- Hosted detection returns a decision and no p-value, so `DetectorScore` gains
  a `verdict` field and `score_is_removed` accepts either kind of result.

## Open items

| ID | Item | Owner | Due |
| --- | --- | --- | --- |
| O1 | ~~Confirm `Qwen/Qwen2.5-1.5B-Instruct` runs under MarkLLM SynthID~~ — done in W1.6 | — | 2026-11-17 |
| O2 | ~~Author affiliation for `main.tex` and `CITATION.cff`~~ — Independent researcher (D15) | — | 2026-11-24 |
| O3 | ~~Record MarkLLM commit and model revisions~~ — commit `0a4fe8c`; HF revisions recorded in W2.1 | W2.1 | 2026-11-24 |
| O4 | ~~Confirm both providers and their terms of service~~ — done; see `docs/ethics.md` §4 | — | 2026-11-17 |
| O5 | Validate the normal-approximation p-value on 100 unwatermarked documents per row | W2.2 | 2026-11-24 |
| O6 | Pin exact attacker snapshots and list prices in `configs/attackers.yaml` — current: `nvidia/Qwen3.6-35B-A3B-NVFP4` (`1355db6a`) and `mistralai/Mistral-Nemo-Instruct-2407` (`04d8a905`). Both cost $0 per call | W2.1 | 2026-11-28 |
| O7 | ~~Second-scheme transfer arms and cells~~ — frozen in `configs/transfer.yaml` (D17) | W4.1 | 2026-12-05 |
