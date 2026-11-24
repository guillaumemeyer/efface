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
