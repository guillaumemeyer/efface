# Regenerate every sample and result, then update PLAN.md

**Status:** plan, not executed
**Date:** 2026-11-28 13:55 PST
**Author:** Hermes (plan mode)
**Target reader:** an implementer who has never seen this repository

---

## 1. Goal

Rebuild every generated sample and every result file from the pinned inputs on
this GB10 host. Then rewrite the status sections of `PLAN.md` so each number
points at a file that exists.

---

## 2. Current context and assumptions

These facts were checked on 2026-11-28. Do not trust older notes over them.

| Fact | Evidence |
| --- | --- |
| `results/` is empty | `ls results` prints nothing. `results/` is gitignored at `.gitignore:52` |
| Prompts are intact | `data/prompts/all.jsonl` holds 400 prompts, 240 search and 160 holdout. Every sha256 matches `data/manifest.json` |
| `.venv` is broken | `.venv/pyvenv.cfg` names Python 3.15 and `.venv/bin/python` does not exist. Only `.venv/bin/efface` is present |
| Host is a GB10 | `nvidia-smi` reports `NVIDIA GB10`. 128 GB unified memory. Kernel 7.0.0-1019-nvidia |
| Python 3.11 is available | `/home/guillaume/.local/bin/python3.11` prints 3.11.15. `uv` is at `/home/guillaume/.local/bin/uv` |
| CUDA torch wheels exist | `download.pytorch.org/whl/cu130` publishes `torch-2.14.1+cu130-cp311-cp311-manylinux_2_28_aarch64.whl` |
| CUDA works on this GPU | The vLLM container runs `torch 2.14.0+cu130` on the GB10: capability `(12, 1)`, arch list `sm_80` to `sm_120`, and a matmul returns a value. `sm_120` code runs on `sm_121` through minor-version compatibility |
| Search attacker is live | vLLM serves `nvidia/Qwen3.6-35B-A3B-NVFP4` on port 8000. `/v1/models` needs `VLLM_API_KEY` from `~/.env` |
| The server is small | vLLM runs with `--max-num-seqs=4`. Concurrency above 4 queues |
| No ablation server | Nothing listens on port 8001. No Mistral weights are in the Hugging Face cache |
| MarkLLM is the wrong commit | `~/MarkLLM` is a shallow clone at `c45ddc4`. `docs/models.md:18` and the paper pin `0a4fe8c`. Upstream has `0a4fe8c` (dated 2026-09-05) |
| The adapter never picks CUDA | `efface/watermark/markllm.py:95` chooses `mps` or `cpu` only. On this host every generation would run on the CPU |
| Tables are placeholders | `paper/tables/singles-g1.tex` and `paper/tables/intensity-g1.tex` contain `\ph{run}`. `paper/` holds 128 `\ph{` markers |
| Build tools exist | `tectonic`, `jq`, and `curl` are on `PATH` |

Assumptions:

1. No old `results/` file must survive. Everything is rebuilt.
2. The paper's pinned MarkLLM commit `0a4fe8c` is the intended detector. Check it
   out instead of recording a deviation.
3. The preregistered 240-document search subset stays. The deviation is already
   logged in `PREREGISTRATION.md` §9 under 2026-11-26.
4. The search attacker stays `qwen36_a3b`. `PREREGISTRATION.md` §9 logs this on
   2026-11-28.
5. Hosted API spend is $0.00. Both attackers are local.

---

## 3. Scope: what this plan regenerates, and what it cannot

The repository has scripts for the artefacts below. Every one of them is in
scope.

| Artefact | File | Script |
| --- | --- | --- |
| Watermarked corpus, 1,200 per row | `results/corpus-{row}-full.jsonl` | `efface.cli generate` |
| Corpus manifest | `results/corpus-manifest.json` | `scripts/describe_corpus.py` |
| Detection corpus and calibration set | `results/detection/corpus-{row}.jsonl`, `calibration-{row}.jsonl` | `scripts/run_detection.py` |
| Fitted null | `results/detection/null-{row}.json` | `scripts/run_detection.py` |
| Detection report and gate | `results/detection/report-{row}.json`, `gate.json` | `scripts/run_detection.py`, `scripts/decide_detection.py` |
| Pilot report | `results/pilot/report.md` | `scripts/run_pilot.py` |
| Attack samples and measurements | `results/cache-{row}-{attacker}/`, `results/measurements-{row}.jsonl` | `scripts/run_search.py` |
| Search log and summary | `results/search-log-{row}*.jsonl`, `results/search-summary-{row}*.json` | `scripts/run_search.py` |
| Control row | `results/control-{row}.json` | `scripts/run_search.py --control` |
| Singles table data | `results/singles-{row}.json`, `.md` | `scripts/build_singles.py` |
| Shortlist re-score | `results/shortlist-full-{row}.jsonl`, `results/shortlist-delta-{row}.json` | `scripts/measure_shortlist.py` |
| LaTeX tables | `paper/tables/singles-{row}.tex`, `intensity-{row}.tex` | `scripts/build_tables.py` |
| Frontier figure | `paper/figures/frontier.pdf` | `scripts/plot_frontier.py` |
| Run log | `results/runlog-{row}.json` | `scripts/build_runlog.py` |

These artefacts have no script. They stay open in `PLAN.md`. Do not fake them.

- `tab:pairs` and `tab:triples` are rows of the search summary. No table writer
  reads them yet.
- `tab:perdomain`, `tab:length`, and `tab:tau` need `efface.cli report`. That
  command is not implemented (`efface/cli.py:401`).
- `tab:ablation` needs a Mistral server on port 8001 and a runner. Neither
  exists.
- Held-out evaluation (W3.6) needs a runner. `measure_shortlist.py` scores the
  full **search** split, not the held-out split.
- Failure cases (W4.7), claims audit (W4.9), and the writing tasks stay with
  Week 4.

---

## 4. Architecture

Run one row end to end, then the second row. Within a row the order is fixed by
data dependencies.

```
prompts ─► corpus ─► calibration + null ─► detection gate ─► search ─► singles
                                                        └─► shortlist re-score
measurements ─► tables
measurements ─► figure
measurements + summary + control ─► run log
all files ─► PLAN.md status
```

Two rules keep the run honest:

1. `search` never runs before the detection gate passes on that row.
2. `PLAN.md` is edited last, from files, never from memory.

---

## 5. Tasks

Work in order. Each phase has a stop rule. Run every command from
`/home/guillaume/code/efface`.

Time estimates assume the normal path. Downloads dominate Phase A.

### Phase A: environment (45-90 min, mostly downloads)

#### A1. Rebuild the virtual environment

```sh
cd /home/guillaume/code/efface
rm -rf .venv
make install
.venv/bin/python -c 'import sys, efface; print(sys.version.split()[0], efface.__version__)'
```

Expected: `3.11.x 0.1.0`.

```sh
make lint
make test
```

Expected: lint prints nothing. Tests end with `NN passed in X.XXs`. Write `NN`
down. Every later test run must show at least `NN` passed.

`rm -rf .venv` removes a broken, gitignored directory only. It holds no package
and no result.

No commit.

#### A2. Install CUDA torch for the GB10

```sh
uv pip install --python .venv/bin/python "torch==2.14.1+cu130" \
  --index-url https://download.pytorch.org/whl/cu130
.venv/bin/python - <<'PY'
import torch
cap = torch.cuda.get_device_capability()
x = torch.randn(256, 256, device="cuda")
print(torch.__version__, torch.cuda.is_available(), cap, float((x @ x).sum()))
print("archs", torch.cuda.get_arch_list())
PY
```

Expected: `2.14.1+cu130 True (12, 1) <some float>`, then an `archs` list that
contains `sm_120` or `sm_121`.

The `sm_120` entry is enough. CUDA keeps binary compatibility inside one major
version, so an `sm_120` kernel runs on `sm_121`. The vLLM container proves it on
this host. Its torch reports `['sm_80', 'sm_90', 'sm_100', 'sm_110', 'sm_120']`,
and a matmul on the GB10 returns a value.

The matmul matters. `cuda.is_available()` only proves that the driver sees the
card. The matmul forces a kernel launch, and a wheel with no kernel for this GPU
fails there, not at import.

Stop rule: stop if any of these holds:

- `torch.cuda.is_available()` prints `False`.
- The capability is not `(12, 1)`.
- The matmul raises `RuntimeError: CUDA error: no kernel image is available for
  execution on the device`.
- The `archs` list has no entry whose major version is 12. A list that stops at
  `sm_100` cannot run on this GPU.

A missing `sm_121` entry alone is not a failure. Record the arch list in the run
notes, then continue.

Do not start a CPU sweep. Report the wheel and the error. The fallback is the
`vllm/vllm-openai` container, which already has a working torch.

#### A3. Install the metric stack and score the fixture

```sh
uv pip install --python .venv/bin/python -e ".[metrics]"
.venv/bin/python -c 'import bert_score, comet, transformers; print(transformers.__version__)'
```

Expected: a 4.x version. `unbabel-comet<3` pins transformers below 5.

```sh
.venv/bin/python scripts/score_pairs.py --pairs tests/fixtures/metrics/pairs.json \
  --device cuda --output results/metrics-fixture.json
```

Expected: ten scored pairs and an aggregate `S` near `0.905`, the value in
`tests/fixtures/metrics/expected.json`. The first run downloads `roberta-large`
and `Unbabel/wmt22-comet-da`, about 4 GB, in 2-5 minutes.

```sh
.venv/bin/python -m pytest tests/test_preservation_fixture.py -q
```

Expected: `1 passed`.

#### A4. Check the attacker and export its settings

```sh
set -a; . ~/.env; set +a
curl -s http://127.0.0.1:8000/v1/models -H "Authorization: Bearer $VLLM_API_KEY" \
  | python3 -c 'import json,sys; print([m["id"] for m in json.load(sys.stdin)["data"]])'
```

Expected: a list that contains `nvidia/Qwen3.6-35B-A3B-NVFP4`. If it differs,
fix `configs/attackers.yaml`. Do not rename the server.

```sh
export QWEN_BASE_URL=http://127.0.0.1:8000/v1
export QWEN_API_KEY="$VLLM_API_KEY"
```

Every later terminal that runs an attacker command needs these two variables.
The shell keeps them between tool calls, but export them again after a restart.

Check that thinking is off:

```sh
curl -s "$QWEN_BASE_URL/chat/completions" -H "Authorization: Bearer $QWEN_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"model":"nvidia/Qwen3.6-35B-A3B-NVFP4","messages":[{"role":"user","content":"Rewrite this sentence: The cat sat on the mat."}],"temperature":0.9,"chat_template_kwargs":{"enable_thinking":false}}' \
  | python3 -c 'import json,sys; m=json.load(sys.stdin)["choices"][0]["message"]; print("content:",bool(m.get("content"))); print("reasoning:",bool(m.get("reasoning_content")))'
```

Expected: `content: True` and `reasoning: False`. If `content` is `False`, stop.
The client raises `EmptyCompletionError` and every attack call fails.

---

### Phase B: pin MarkLLM and fix the device choice (30-50 min)

#### B1. Check out the pinned detector commit

```sh
git -C ~/MarkLLM status --short
git -C ~/MarkLLM fetch --depth 1 origin 0a4fe8c
git -C ~/MarkLLM checkout 0a4fe8c
git -C ~/MarkLLM rev-parse --short HEAD
```

Expected: the status prints nothing, and the last line is `0a4fe8c`.

Stop rule: if the fetch fails, stop and report. Do not run with `c45ddc4`. The
paper names `0a4fe8c`.

#### B2. Check the adapter contract still holds

```sh
grep -n "class SynthIDConfig" ~/MarkLLM/watermark/synthid/synthid.py
grep -n "def compute_g_values\|def compute_eos_token_mask\|def compute_context_repetition_mask" \
  ~/MarkLLM/watermark/synthid/synthid.py
grep -n "watermark_mode\|threshold" ~/MarkLLM/config/SynthID.json
```

Expected: all four names and the config keys are present. If one is missing,
stop. The adapter in `efface/watermark/markllm.py` and
`efface/detect/markllm.py` would need a patch first.

#### B3. Write the failing device test (RED)

Edit `tests/test_generate.py`. Add this import at the top:

```python
from efface.watermark.markllm import pick_device
```

Add this test at the end of the file:

```python
def test_pick_device_prefers_cuda_then_mps_then_cpu():
    assert pick_device(cuda=True, mps=True) == "cuda"
    assert pick_device(cuda=False, mps=True) == "mps"
    assert pick_device(cuda=False, mps=False) == "cpu"
```

Run:

```sh
.venv/bin/python -m pytest tests/test_generate.py -q
```

Expected: collection fails with `ImportError: cannot import name 'pick_device'`.
That is the RED state.

#### B4. Implement the helper and use it (GREEN)

Edit `efface/watermark/markllm.py`. Add this function after `derive_keys`:

```python
def pick_device(*, cuda: bool, mps: bool) -> str:
    """The first available accelerator, else the CPU."""
    if cuda:
        return "cuda"
    if mps:
        return "mps"
    return "cpu"
```

Replace line 95 inside `_load`:

```python
        self._device = self.device or pick_device(
            cuda=torch.cuda.is_available(),
            mps=torch.backends.mps.is_available(),
        )
```

Edit `scripts/spike_mps.py`. Replace the same fallback at line 52:

```python
    device = args.device or pick_device(
        cuda=torch.cuda.is_available(),
        mps=torch.backends.mps.is_available(),
    )
```

Add the import above `from watermark.synthid.synthid import SynthID`:

```python
    from efface.watermark.markllm import pick_device
```

This second edit stops the spike and the adapter from disagreeing about the
device. Fix the call site, not only the reported one.

Run:

```sh
.venv/bin/python -m pytest tests/test_generate.py -q
make test
make lint
```

Expected: `NN + 1 passed`, then clean lint.

Commit:

```sh
git add efface/watermark/markllm.py scripts/spike_mps.py tests/test_generate.py
git commit -m "Pick CUDA before MPS so generation runs on the GB10"
```

#### B5. Spike both generators on CUDA

```sh
.venv/bin/python scripts/spike_mps.py --device cuda --model facebook/opt-1.3b \
  --max-new-tokens 300 --output results/perf-opt.json
.venv/bin/python scripts/spike_mps.py --device cuda \
  --model HuggingFaceTB/SmolLM2-1.7B-Instruct --max-new-tokens 300 \
  --output results/perf-smollm.json
```

Expected, in each JSON:

- `"device": "cuda"`
- `"generate_seconds"` is a number, and `"tokens_per_second"` is above 10
- `"detection": {"score": ...}` is above the threshold `0.52`
- `"text_chars"` is above 800

Stop rule: a score below `0.52`, or empty text, means generation or detection is
broken. Stop before Phase C.

Record the two `tokens_per_second` values. They set the corpus time estimate.

---

### Phase C: watermarked corpus (1-3 h per row)

#### C1. Check the prompt files

```sh
.venv/bin/python - <<'PY'
import hashlib, json, pathlib
m = json.load(open("data/manifest.json"))
for name, d in m["domains"].items():
    p = pathlib.Path(d["path"])
    h = hashlib.sha256(p.read_bytes()).hexdigest()
    print(name, "OK" if h == d["sha256"] else "MISMATCH")
p = pathlib.Path(m["combined"]["path"])
h = hashlib.sha256(p.read_bytes()).hexdigest()
print("all", "OK" if h == m["combined"]["sha256"] else "MISMATCH")
PY
```

Expected: four `OK` lines and `all OK`. On a `MISMATCH`, rebuild the prompts
with `scripts/build_prompts.py`. The MarkMyWords source is present at
`data/sources/markmywords-tasks.json`.

#### C2. Generate the G1 corpus

```sh
.venv/bin/python -m efface.cli generate --config configs/generators.yaml --row g1 \
  --prompts data/prompts/all.jsonl --output results/corpus-g1-full.jsonl \
  --batch-size 8 --seed 0
```

Expected: `generate: wrote 1200 records to results/corpus-g1-full.jsonl`.

Check:

```sh
wc -l results/corpus-g1-full.jsonl
.venv/bin/python - <<'PY'
import collections, json
rows = [json.loads(line) for line in open("results/corpus-g1-full.jsonl")]
print(len(rows), "records", len({r["doc_id"] for r in rows}), "unique")
print("keys", dict(collections.Counter(r["key"] for r in rows)))
print("empty", sum(1 for r in rows if not r["text"].strip()))
PY
```

Expected: `1200 records 1200 unique`, three keys with 400 each, `empty 0`.

Time: 400 tokens for 1,200 documents at batch 8. Use the B5 rate. Expect
30-120 minutes.

#### C3. Generate the G2 corpus

```sh
.venv/bin/python -m efface.cli generate --config configs/generators.yaml --row g2 \
  --prompts data/prompts/all.jsonl --output results/corpus-g2-full.jsonl \
  --batch-size 8 --seed 0
```

Expected: `generate: wrote 1200 records to results/corpus-g2-full.jsonl`. Run
the C2 verification again with `g2`.

#### C4. Describe both corpora

```sh
.venv/bin/python scripts/describe_corpus.py --rows g1 g2
```

Expected: JSON with, for each row, `"records": 1200`, `"unique_doc_ids": 1200`,
`"prompts": 400`, `"keys": {"3": 400, "42": 400, "1234": 400}`, a `sha256`, and
a `tokens.median` near 400. The command writes
`results/corpus-manifest.json`.

Keep the two sha256 values for `PLAN.md`.

---

### Phase D: nulls and the detection gate (1-2 h per row)

#### D1. Run the G1 detection check

```sh
.venv/bin/python scripts/run_detection.py --row g1 --per-domain 25 \
  --calibration 220 --out-dir results/detection
```

Expected sequence:

- `g1: 100 watermarked prompts, 140 calibration prompts`
- `watermarked corpus: wrote 300 records ...`
- `calibration corpus: wrote 220 records ...`
- `null: fitted on NNN documents`
- `scores: wrote NNN records ...`
- `g1: G2b PASS. TPR 0.9xx (Wilson 0.9xx-0.9xx) on NNN documents; TPR@1%FPR 0.9xx`

The exact TPR is unknown. The gate needs a TPR at α = 0.05 of at least 0.80 and
a Wilson lower bound of at least 0.70. It also needs at least 200 scored
documents and 200 calibration documents.

#### D2. Run the G2 detection check

```sh
.venv/bin/python scripts/run_detection.py --row g2 --per-domain 25 \
  --calibration 220 --out-dir results/detection
```

Same expected shape with `g2`.

#### D3. Decide the gate

```sh
.venv/bin/python scripts/decide_detection.py
```

Expected: a Markdown table for both rows and the line `**G2b: PASS.**`. The
command writes `results/detection/gate.json` and `results/detection/report.md`.

Stop rule: on `**G2b: FAIL.**`, stop the attack work for the failing row. Skip
to Phase H and write the protocol-only status. The preregistration forbids a
robustness claim from that row.

---

### Phase E: pilot (20-40 min)

```sh
.venv/bin/python scripts/run_pilot.py --row g1 \
  --corpus results/detection/corpus-g1.jsonl --documents 20
```

Expected: one line per document, then a report at `results/pilot/report.md`.

Accept the pilot only when all three hold:

1. No attack output is empty or shorter than 200 characters.
2. Mean removal under `instruction_paraphrase` lies between 0.0 and 1.0.
3. The cost line is `$0.00`.

On a failure, read the report. An empty output points at thinking mode or the
server. Stop before Phase F.

---

### Phase F: search sweep (8-30 h per row)

Record the wall clock. Run these two commands at the start and end of each row:

```sh
date -u +%Y-%m-%dT%H:%M:%SZ
```

Keep the two strings. Phase G3 needs them.

#### F0. Smoke one strategy end to end

```sh
.venv/bin/python scripts/run_search.py --row g1 \
  --corpus results/corpus-g1-full.jsonl --limit-docs 8 --docs-per-strategy 8 \
  --stop-after 1 --workers 2 --metric-device cuda --comet-gpus 1 \
  --measurements results/smoke-measurements-g1.jsonl \
  --log results/smoke-log-g1.jsonl --summary results/smoke-summary-g1.json
```

Expected: `documents for this run: 8`, one `measured ...` line, and a summary
with `"stop_reason"` naming the stop-after rule.

```sh
tail -1 results/smoke-measurements-g1.jsonl | jq '{strategy, removal, preservation, n_documents, failed_documents, estimated_cost_usd}'
```

Expected: `"failed_documents": 0`, `"n_documents": 8`,
`"estimated_cost_usd": 0.0`.

Time the line. Use it to estimate Phase F. With `--max-num-seqs=4`, keep
`--workers` between 8 and 16. More workers only queue.

#### F1. G1 depth-1 sweep with the control

```sh
.venv/bin/python scripts/run_search.py --row g1 \
  --corpus results/corpus-g1-full.jsonl --docs-per-strategy 240 \
  --max-depth 1 --control --workers 12 \
  --metric-device cuda --comet-gpus 1 \
  --measurements results/measurements-g1.jsonl \
  --log results/search-log-g1-depth1.jsonl \
  --summary results/search-summary-g1-depth1.json
```

Expected: `documents for this run: 240`, `control unicode_scrub: removal 0.0xx,
S 0.9xx`, and a final `search: ... recommended ...` line.

This run measures every swept intensity of every tactic, every depth-1 tactic at
its operating intensity, and the control. Time: 2-6 h.

#### F2. Check the G1 measurement rows

```sh
.venv/bin/python - <<'PY'
import json
rows = [json.loads(line) for line in open("results/measurements-g1.jsonl")]
print(len(rows), "rows")
print("failed", sum(r.get("failed_documents", 0) for r in rows))
print("docs", sorted({r["n_documents"] for r in rows}))
print("prompts", sorted({r["n_prompts"] for r in rows}))
PY
```

Expected: `failed 0`, `docs [240]`, `prompts [20]`.

Stop rule: any nonzero `failed_documents` invalidates the row for search. Move
the file to `results/archive-{date}/` and re-measure. The attack cache keeps the
successful calls, so only failures repeat.

#### F3. Build the G1 singles table data

```sh
.venv/bin/python scripts/build_singles.py --row g1
```

Expected: a Markdown table where every tactic has an intensity and a removal
value, then:

```sh
jq '{control_passes, control_gap, unattacked_tpr, expected_control_removal}' \
  results/singles-g1.json
```

Expected: `"control_passes": true` and `"control_gap"` at or below `0.05`.
Stop rule: a `false` value means the detector or the corpus is wrong. Do not
start depth 2. Report the gap.

#### F4. G2 depth-1 sweep, validation, and singles

Repeat F1 to F3 with `--row g2` and `g2` in every path. Use the same
`--workers` value.

Run rows one at a time. One GPU serves one vLLM instance and the metric models.

#### F5. G1 full three-pass search

```sh
.venv/bin/python scripts/run_search.py --row g1 \
  --corpus results/corpus-g1-full.jsonl --docs-per-strategy 240 \
  --control --workers 12 --metric-device cuda --comet-gpus 1 \
  --measurements results/measurements-g1.jsonl \
  --log results/search-log-g1.jsonl \
  --summary results/search-summary-g1.json
```

The run resumes from `results/measurements-g1.jsonl`. Depth-1 rows are not
re-measured.

Expected: new `measured ...` lines for depth-2 and depth-3 nodes, then
`search: ... recommended <strategy>`.

```sh
jq '{stop_reason, recommended, attacker, shortlist}' results/search-summary-g1.json
```

Expected: `attacker.id` is `qwen36_a3b`, `shortlist` has six entries, and
`stop_reason` is `null` or a documented budget reason.

Time: 6-25 h.

#### F6. G2 full three-pass search

Repeat F5 with `--row g2` and `g2` in every path. Run it after G1 finishes.

#### F7. Re-score the shortlist on the full search split

```sh
.venv/bin/python scripts/measure_shortlist.py --row g1 \
  --summary results/search-summary-g1.json \
  --output results/shortlist-full-g1.jsonl \
  --report results/shortlist-delta-g1.json \
  --workers 12 --metric-device cuda --comet-gpus 1
```

Expected: `full split: NNN documents` with NNN near 700, one line per
shortlisted chain, then a report.

```sh
jq 'keys' results/shortlist-delta-g1.json
```

Read the keys, then print the per-chain deltas. A `delta_removal` under `0.05`
means the 240-document subset was a fair proxy. Report a larger delta.

Repeat for g2:

```sh
.venv/bin/python scripts/measure_shortlist.py --row g2 \
  --summary results/search-summary-g2.json \
  --output results/shortlist-full-g2.jsonl \
  --report results/shortlist-delta-g2.json \
  --workers 12 --metric-device cuda --comet-gpus 1
```

---

### Phase G: derived artefacts (40-80 min)

#### G1. Build the LaTeX tables

```sh
make tables ROW=g1
make tables ROW=g2
git diff --stat paper/tables
```

Expected: both `.tex` files change, and the diff shows no `\ph{run}` lines.

```sh
grep -c '\\ph{' paper/tables/singles-g1.tex paper/tables/intensity-g1.tex
```

Expected: `0` for both files.

#### G2. Build the frontier figure

```sh
make figure ROW=g1
ls -l paper/figures/frontier.pdf
```

Expected: the file exists with a new timestamp and a size above 10 kB.

#### G3. Build the run logs

```sh
.venv/bin/python scripts/build_runlog.py --row g1 \
  --measurements results/measurements-g1.jsonl \
  --summary results/search-summary-g1.json \
  --control results/control-g1.json \
  --start <G1 start ISO> --end <G1 end ISO> \
  --out results/runlog-g1.json
.venv/bin/python scripts/build_runlog.py --row g2 \
  --measurements results/measurements-g2.jsonl \
  --summary results/search-summary-g2.json \
  --control results/control-g2.json \
  --start <G2 start ISO> --end <G2 end ISO> \
  --out results/runlog-g2.json
jq '{documents, measurements, evaluated, estimated_cost_usd, cost_matches_summary, wall_clock_seconds}' results/runlog-g1.json
```

Expected: `"estimated_cost_usd": 0.0`, `"cost_matches_summary": true`, and
`wall_clock_seconds` above 0.

#### G4. Build the PDF

```sh
make pdf
```

Expected: `paper/main.pdf` is rebuilt with no error.

#### G5. Commit the generated tables and figure

```sh
git add paper/tables paper/figures
git commit -m "Regenerate the result tables and the frontier figure"
```

Do not commit `results/`. It is gitignored by design.

---

### Phase H: update PLAN.md (1-2 h)

Edit `PLAN.md` only after Phases C to G finish. Every number below comes from a
named file.

#### H1. Collect the values

```sh
jq '.rows | to_entries[] | {row: .key, records: .value.records, below: .value.tokens.below_minimum, sha: .value.sha256[0:12]}' results/corpus-manifest.json
jq '{row, tpr_at_alpha, wilson_lower, wilson_upper, tpr_at_1pct_fpr_parametric, gate}' results/detection/report-g1.json
jq '{g2b_passes}' results/detection/gate.json
jq '{control_passes, control_gap, unattacked_tpr, singles: [.singles[0:3][] | {tactic, removal, preservation}]}' results/singles-g1.json
jq '{recommended, stop_reason, attacker: .attacker.id}' results/search-summary-g1.json
jq '.' results/shortlist-delta-g1.json
jq '{wall_clock_seconds, estimated_cost_usd, measurements, evaluated}' results/runlog-g1.json
```

Copy the output into a scratch note. Do not retype a number by hand.

#### H2. Replace the status paragraph

Find the line that starts with `**Status 2026-11-26:**` in `PLAN.md`, near line
12. Remove it and write this paragraph. Fill every `{}` from H1.

```markdown
**Status 2026-11-28:** Every artefact under `results/` was regenerated on the
GB10 host from the pinned inputs. The detector is MarkLLM at `0a4fe8c` and the
search attacker is the local `nvidia/Qwen3.6-35B-A3B-NVFP4`. Each generator row
produced {records} watermarked documents, with {below_g1} on G1 and {below_g2}
on G2 below the 150-token floor. Unattacked detection at α = 0.05 is {tpr_g1}
on G1 (Wilson lower bound {low_g1}) and {tpr_g2} on G2 ({low_g2}), so G2b
{passes}. The control removes {control_g1} on G1 against {expected_g1}
expected. The strongest singles are {tactic_1} ({removal_1} at S
{preservation_1}), {tactic_2} ({removal_2} at S {preservation_2}), and
{tactic_3} ({removal_3} at S {preservation_3}). The search recommends
{strategy} at S {S} with removal {removal} on the 240-document subset. The
full-split re-score moved removal by at most {delta}. API spend is $0.00. Wall
clock is {hours_g1} h for G1 and {hours_g2} h for G2. No number in this
paragraph lacks a file behind it.
```

No number may come from the old Mac runs. The old values `0.976`, `0.951`,
`1.000`, `0.987`, and `0.024` are stale. Remove them.

#### H3. Rewrite the "Data" and "Environment" bullets in §1

Replace the two bullets under "## 1. Starting point" with text that uses the
same H1 values. The data bullet must state 400 prompts, 240 search and 160
holdout, 1,200 records per row, the batch size, and the two discard counts. The
environment bullet must name Ubuntu on a GB10, `torch 2.14.1+cu130`,
`transformers 4.x`, the local vLLM attacker, and `$0.00` spend.

#### H4. Add a regeneration table to PLAN.md

Insert a new subsection after §1a. Title it `## 1b. Regeneration run
(2026-11-28)`. Add this table and fill it from H1:

```markdown
| Artefact | Command | Count | sha256 (first 12) | Wall clock |
| --- | --- | --- | --- | --- |
| G1 corpus | `efface.cli generate --row g1` | 1200 | {sha} | {h} h |
| G2 corpus | `efface.cli generate --row g2` | 1200 | {sha} | {h} h |
| G1 detection | `scripts/run_detection.py --row g1` | {n} | n/a | {h} h |
| G2 detection | `scripts/run_detection.py --row g2` | {n} | n/a | {h} h |
| G1 search | `scripts/run_search.py --row g1` | {strategies} strategies | n/a | {h} h |
| G2 search | `scripts/run_search.py --row g2` | {strategies} strategies | n/a | {h} h |
```

#### H5. Record the two defects in §1a

Add these rows to the defect table:

```markdown
| I10 | `MarkLLMBackend._load` chose `mps` or `cpu` only, so generation fell back to the CPU on the GB10 | Add `pick_device` and try CUDA first | {commit} |
| I11 | The MarkLLM checkout was `c45ddc4`, while the paper pins `0a4fe8c` | Fetch and check out `0a4fe8c` before regenerating | n/a |
```

Use the B4 commit hash from `git log -1 --format=%h`.

#### H6. Update the task boxes in §5

Tick a box only when the named file exists. Use these rules:

| Task | Condition | Date to write |
| --- | --- | --- |
| W3.1 | `results/corpus-manifest.json` has 1,200 per row | the corpus date |
| W3.2 | `results/singles-{row}.json` has `control_passes: true` | the singles date |
| W3.3 | `paper/tables/intensity-{row}.tex` has no `\ph{` | the tables date |
| W3.4 | `results/search-summary-{row}.json` has a depth-2 beam | the search date |
| W3.5 | the same summary has a depth-3 beam, or a recorded stop reason | the search date |
| W3.9 | `results/runlog-g1.json` and `runlog-g2.json` exist | the runlog date |

Leave W3.6, W3.7, W3.8, W3.10, W3.11, and W3.12 open. Add one sentence under
W3.12: "No script regenerates this file yet. See §3 of the regeneration plan."

#### H7. Update §7 and §12

Recount the placeholders:

```sh
for f in paper/sections/*.tex paper/appendix/*.tex; do
  printf '%s %s\n' "$(grep -o '\\ph{' "$f" | wc -l)" "$f"
done
```

Replace the §7 table counts with the output. `paper/tables/` must show zero.

In §12, add one measured row to the budget table:

```markdown
| Regenerated sweep, both rows | {hours} h wall clock | `results/runlog-g1.json` and `results/runlog-g2.json` |
```

#### H8. Add the GB10 row to docs/perf.md

Append a new section `## GB10 run (2026-11-28)` to `docs/perf.md`. Copy the two
JSON files from B5. State the device, torch version, tokens per second, and
detection score for both models. Leave the old M5 section in place as history.

#### H9. Lint and commit the record

```sh
python3 .agents/skills/chat/ste100/scripts/ste-lint.py PLAN.md
make lint
make test
git add PLAN.md docs/perf.md
git commit -m "Record the regenerated samples and results in PLAN.md"
```

Expected: the linter exits 0 or prints advisory findings only. Fix hard
violations. Lint is clean. Tests pass at `NN + 1`.

---

## 6. Validation

Run these checks after Phase G. Each one has a pass condition.

| Check | Command | Pass condition |
| --- | --- | --- |
| Corpora | `wc -l results/corpus-g{1,2}-full.jsonl` | `1200` twice |
| Corpus manifest | `jq '.rows | map_values(.records)' results/corpus-manifest.json` | both `1200` |
| Detection gate | `jq '.g2b_passes' results/detection/gate.json` | `true` |
| Null is fitted | `jq '.rows[0].null.source' results/detection/gate.json` | `empirical` |
| Control check | `jq '.control_passes' results/singles-g1.json` | `true` |
| Search completed | `jq '.stop_reason' results/search-summary-g1.json` | `null` or a budget reason |
| Shortlist | `jq '.shortlist | length' results/search-summary-g1.json` | `6` |
| Shortlist delta | the per-chain `delta_removal` values | each at or below `0.05`, or reported |
| Tables | `grep -c '\\ph{' paper/tables/*.tex` | `0` |
| Figure | `test -s paper/figures/frontier.pdf && echo ok` | `ok` |
| Run log | `jq '.cost_matches_summary' results/runlog-g1.json` | `true` |
| PDF | `make pdf` | exit 0 |
| Suite | `make lint && make test` | clean lint, `NN + 1` passed |
| Record | `git status --short` | only intended files |

Definition of regenerated:

1. Every artefact in §3 exists, except the six that no script can build.
2. Every number in the new `PLAN.md` status paragraph traces to one of those
   files.
3. No stale Mac number survives in `PLAN.md`.
4. The working tree is committed, and `results/` stays untracked.

---

## 7. Risks, tradeoffs, and open questions

| Risk | Likelihood | Effect | Mitigation |
| --- | --- | --- | --- |
| The cu130 wheel has no 12.x kernel at all | Low | `cuda.is_available()` is false, or the matmul fails | A2 matmul check. Fall back to the NGC PyTorch container or the vLLM image, which already run on this GPU |
| MarkLLM `0a4fe8c` changed the SynthID API | Low | The adapter breaks | B2 check. Patch the adapter and add a test before any long run |
| vLLM serves 4 sequences only | High | 12 workers queue, and the sweep runs long | Measure in F0. Raise `--max-num-seqs` in `~/compose.yaml` only if the GPU has headroom |
| One GPU is shared by generation, metrics, and vLLM | Medium | Slow runs or OOM | Phases C and D run with the attacker idle. Metric scoring starts after generation ends |
| The detection gate fails on a row | Low | No robustness claim for that row | D3 stop rule. `PLAN.md` reports the detection curve only |
| A parse error in one attacker reply fails documents | Medium | A measurement row is invalid | F2 check. Re-measure the row, the cache keeps the successes |
| The search costs more wall clock than the window | Medium | The sweep stops mid-depth | Run with resumable measurements and `--stop-after`. Report the reached depth |
| Two rows run at once | Medium if rushed | GPU thrash and mixed timings | Run rows sequentially. The lock file blocks a duplicate row, not a duplicate GPU |

Tradeoffs:

- A CPU fallback keeps the pipeline alive but multiplies the corpus time by
  about 20. Use it only for a smoke test, never for the full corpus.
- The 240-document subset trades search coverage for time. It is preregistered,
  and the full-split re-score measures the gap.
- Regeneration discards comparability with the old Mac numbers. That is
  intended. The old numbers were produced by a different device, attacker, and
  detector commit.

Open questions:

1. **Ablation.** No Mistral server and no runner exist. The plan leaves
   `tab:ablation` open. Start the 8001 profile only when a runner exists.
2. **Server concurrency.** `--max-num-seqs=4` belongs to `~/compose.yaml`, not
   this repo. Changing it changes the run speed, not the result. Record the
   value in the run log notes.
3. **Held-out evaluation.** `measure_shortlist.py` scores the search split. A
   held-out runner is new code, outside this plan.

---

## 8. Time estimate

| Phase | Machine time | Attention |
| --- | --- | --- |
| A. Environment | 45-90 min | 20 min |
| B. MarkLLM and device | 30-50 min | 30 min |
| C. Corpora, both rows | 1-4 h | 20 min |
| D. Detection, both rows | 2-4 h | 20 min |
| E. Pilot | 20-40 min | 10 min |
| F. Search, both rows | 12-50 h | 1 h |
| G. Tables, figure, run log | 40-80 min | 20 min |
| H. PLAN.md and docs | 1-2 h | 1-2 h |
| **Total** | **2-4 days wall clock** | **3-4 h** |

Phase F dominates. Run it overnight, per row.
