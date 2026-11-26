# Run log (W3.9)

`scripts/build_runlog.py` writes one JSON document per generator row: the API
cost recorded against the measurement rows, the search counts, the control
result, and the wall clock for the run window. The document is written to
`results/runlog.json` by default, and `results/` is gitignored, so it is
regenerated rather than committed.

## Sources

| File | Read for | Required |
| --- | --- | --- |
| `results/measurements-{row}.jsonl` | one row per measured strategy: `estimated_cost_usd`, `removal`, `preservation`, `n_documents`, `n_prompts`, `failed_documents` | yes |
| `results/search-summary-{row}-depth1.json` | `evaluated` and `estimated_cost_usd` | no |
| `results/control-{row}.json` | `removal` and `preservation` of the Unicode control | no |

Paths may be absolute or relative; the `sources` list repeats them exactly as
supplied. When `--summary` or `--control` is omitted, the corresponding fields
are null and the file is not listed.

The measurement rows must agree on `n_documents` and `n_prompts`, and every row
must carry `estimated_cost_usd`; the script stops otherwise.

## Schema

| Field | Type | Description |
| --- | --- | --- |
| `generated_at` | string | UTC build time, not the run start |
| `sources` | list of strings | files read, in the order listed above |
| `row` | string | generator row, `g1` or `g2` |
| `documents.n_documents` | int | documents per measurement row |
| `documents.n_prompts` | int | prompts per measurement row |
| `documents.failed_document_attacks` | int | sum of `failed_documents` across rows |
| `documents.document_set_sha256` | string or null | fixed document sample, when the rows carry it |
| `measurements` | int | number of measurement rows |
| `evaluated` | int or null | strategies the search scored, from the summary |
| `estimated_cost_usd` | float | sum of the row costs, rounded to four decimals |
| `summary_estimated_cost_usd` | float or null | the summary's own total |
| `cost_difference_usd` | float or null | measurement sum minus summary total |
| `cost_matches_summary` | bool or null | absolute difference at most $0.01 |
| `control` | object or null | `strategy`, `removal`, `preservation`, `n_documents` |
| `wall_clock_seconds` | float or null | elapsed time, only with `--start` and `--end` |
| `notes` | list of strings | every `--notes` value, in order |

`--start` and `--end` must be supplied together, in ISO 8601. A timestamp
without an offset is read as UTC; an end before the start is an error. The wall
clock is never inferred from file modification times.

## Measured, supplied, omitted

Measured and copied from the files: document and failed-document counts, the
measurement count, the summed cost, the summary's `evaluated` and total, and the
control rates. The per-row cost is estimated by `scripts/run_search.py` from
character counts at the configured list prices; it covers API calls only.

Supplied on the command line: `--row`, the file paths, `--start` and `--end`,
`--notes`, and `--out`.

Not instrumented: GPU hours for local generation, detection, and metric
scoring. They are left out rather than estimated. No power or energy figure is
recorded either.

## Regenerate the G1 entry

```sh
python scripts/build_runlog.py --row g1 \
  --measurements results/measurements-g1.jsonl \
  --summary results/search-summary-g1-depth1.json \
  --control results/control-g1.json
```

Output for G1, built 2026-11-26:

```json
{
  "generated_at": "2026-11-26T14:13:57+00:00",
  "sources": [
    "results/measurements-g1.jsonl",
    "results/search-summary-g1-depth1.json",
    "results/control-g1.json"
  ],
  "row": "g1",
  "documents": {
    "n_documents": 697,
    "n_prompts": 240,
    "failed_document_attacks": 6,
    "document_set_sha256": null
  },
  "measurements": 27,
  "evaluated": 26,
  "estimated_cost_usd": 10.9503,
  "summary_estimated_cost_usd": 10.9503,
  "cost_difference_usd": 2.6e-05,
  "cost_matches_summary": true,
  "control": {
    "strategy": "unicode_scrub@1",
    "removal": 0.024390243902439025,
    "preservation": 0.9473295502546357,
    "n_documents": 697
  },
  "wall_clock_seconds": null,
  "notes": []
}
```

The 27 measurement rows sum to $10.9503, against $10.9503 in the search
summary; the difference is $0.000026. The 27th row is the Unicode control,
measured by `scripts/run_search.py --control` before the search and not scored
by it, so `evaluated` is 26. The control is the `unicode_scrub@1` row from the
same corpus. `wall_clock_seconds` is null because the G1 run window was not
recorded; pass `--start` and `--end` when the timestamps are kept.

## G2

The G2 sweep is live, so its measurement file is partial and its numbers change
between runs. The script reads whatever rows are present: `evaluated` and the
summary cost stay null until the G2 summary exists, and the cost is the sum over
the rows measured so far. Run the same command with `--row g2` once the sweep
and its summary are complete. Do not commit a partial G2 document.

## Caveats

- The cost is a list-price estimate for attack calls. Local compute and metric
  scoring are not priced, and the estimate ignores cache discounts.
- `failed_document_attacks` counts failed attacker calls across strategies, not
  distinct documents; a document can fail under more than one strategy.
- The G1 rows and the current G2 rows do not carry `document_set_sha256`, so
  that field is null.
- `results/runlog.json` is gitignored. Regenerate it with the command above
  instead of forcing it into the tree.
