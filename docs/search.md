# Chain search (W2.9)

The search implements the three passes in paper §5 and reads every budget rule
from `configs/search.yaml` and `configs/tactics.yaml`. It consumes measurements
rather than running attacks itself: a scorer maps a strategy to a removal rate
and a mean preservation score. Week 3 supplies those measurements from a corpus
run; the tests supply a hand-computed fixture.

```sh
python -m efface.cli search \
  --measurements results/measurements.jsonl \
  --log results/search-log.jsonl \
  --summary results/search-summary.json
```

A measurement row is one line:

```json
{"strategy": [{"tactic": "instruction_paraphrase", "intensity": 0.7}, {"tactic": "typo_noise", "intensity": 0.05}],
 "removal": 0.61, "preservation": 0.83, "n_documents": 720, "n_prompts": 240}
```

## Passes

1. **Intensity map.** Every swept level of every tactic is measured. The
   operating intensity is the highest-removal level whose mean preservation is
   at least `semantic_floor - floor_tolerance`; ties break toward higher
   preservation, then the milder level. A tactic with no admissible level is
   reported as a depth-one row and never placed in a chain.
2. **Compositions.** Depth one measures every tactic at its operating
   intensity. The beam has width 8: four slots by removal, two by preservation,
   two by the family of the final step. Before the beam grows past depth one, the
   declared 57 pairs are measured. Four rules bound extensions: the prefix floor,
   the additive headroom prediction (`S(p) + S(t) - 1 < τ - 0.10`), the screen
   margin, and the rule that a measured step must beat its best prefix by the
   minimum detectable difference.
3. **Shortlist intensities.** The five highest-removal admissible chains and the
   best single tactic get one coordinate pass. Each step tries the next stronger
   swept intensity and keeps it only when preservation stays admissible and
   removal rises by at least 0.05.

## Log

`results/search-log.jsonl` is append-only JSON Lines. One record per decision:

| `event` | Fields |
| --- | --- |
| `evaluated` | `strategy`, `depth`, `origin`, `parent`, `removal`, `preservation`, `admissible` |
| `skipped` | `strategy`, `parent`, `rule`, `detail` |
| `dropped` | `strategy`, `rule`, `detail` |
| `screen_no_gain` | `strategy`, `better_prefix`, `removal`, `prefix_removal` |
| `operating_intensity` | `tactic`, `level`, `rule`, `removal`, `preservation` |
| `beam` | `depth`, `members` |
| `shortlist_step` | `strategy`, `step`, `tactic`, `from_level`, `to_level`, `kept` |
| `shortlist` | `chains` |
| `stopped` | `depth`, `reason` |
| `result` | `recommended`, `summary` |

`rule` is one of `floor`, `headroom`, `screen_no_gain`, `no_gain`,
`no_operating_intensity`. The skip sample that R4 requires is drawn from the
`skipped` records; `search-summary.json` holds the beam membership at each
depth, the operating intensities, and the shortlist.

## Tests

`tests/test_search.py` runs the engine on a four-tactic fixture whose
preservation cost is additive and whose only order interaction is a fixed
bonus. Every beam membership, skip, and drop in the assertions was computed by
hand before the test ran. The test file also checks that the real configuration
builds the declared 57 order-screen pairs.

## Corpus runs

`scripts/run_search.py` wires the engine to a real corpus. It attacks the
search-split documents, detects each under its generating key, scores BERTScore
and COMET, and appends one measurement row per strategy. Every row carries its
estimated API cost; a run stops at the configured cap and resumes from the JSONL.

```sh
env QWEN_BASE_URL=http://localhost:8000/v1 QWEN_API_KEY="$VLLM_API_KEY" \
  python scripts/run_search.py --row g1 --workers 16 \
  --measurements results/measurements-g1.jsonl
```

Useful limits: `--limit-docs` for a smoke test, `--stop-after N` to measure at
most N new strategies, and `--max-cost-usd` to stop before the next strategy.

`--docs-per-strategy 240` scores search decisions on a fixed balanced subset:
20 prompts per domain with all three keys, hashed into every measurement row as
`document_set_sha256`. Whole prompts stay together, so the document clustering
is unchanged. This is a deviation from paper §5 ("every evaluated chain is
scored on the full search split"): shortlisted chains would still be scored on
the full split and on held-out, and the deviation needs a dated entry in
`PREREGISTRATION.md` §9 before it is used.

### Metric throughput (2026-11-24, M5)

| Metric | Device | Batch | Seconds per pair |
| --- | --- | --- | --- |
| BERTScore-F1 | MPS | 64 | ~0.09 |
| COMET | MPS | 32 | ~0.28 |
| COMET | CPU | 32 | ~1.5 |

At 720 search-split documents, one strategy costs about 4.4 minutes of metric
time. The plan's 204 nodes per row therefore need about 15 hours of metrics,
against the 8–15 hours estimated in `docs/budget.md`. The first measurement
was three times slower because `bert_score.score` reloaded roberta-large on
every call; `BertScore` now holds a `BERTScorer`.

## Failure handling

A row is written with `failed_documents` counting the documents whose attack or
detection raised. Any nonzero count invalidates the row for search purposes:
archive the row and re-measure it. The attack cache keeps the successful
documents, so only the failed calls are repeated.

The scorer distinguishes two cases. A provider error after the client's five
attempts marks the document failed and the run continues. HTTP 402 (payment
required) is raised immediately as `PaymentRequiredError`; the run stops and
writes its partial log rather than filling with zero-removal rows.

A reply with `reasoning_content` and no `content` raises
`EmptyCompletionError` and stops the call. That happens when thinking mode is
on: Qwen3 then puts its text in `reasoning_content`. The config disables
thinking, so a run that hits this has a config or server problem.

The masked-LM filler bounds its window by tokens and keeps the mask inside it,
so documents longer than roberta-large's 514 positions no longer fail.
