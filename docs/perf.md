# Throughput spike (Gate G1)

**Date:** 2026-11-17
**Machine:** Apple M5, 24 GB unified memory, macOS 27.3
**Python:** 3.11.15
**torch:** 2.15.0 (MPS available)
**transformers:** 4.57.6 (the `metrics` extra pins `unbabel-comet`, which pins this version)
**MarkLLM:** commit `0a4fe8c`
**Command:**

```sh
.venv/bin/python scripts/spike_mps.py --markllm-dir ~/MarkLLM \
  --model <model> --max-new-tokens 300
```

## Measurements

| Model | Load (s) | Generate (s) | Tokens | Tokens/s | Detect (s) | Peak MPS (GB) | Score |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `facebook/opt-1.3b` | 2.8 | 5.85 | 199 | 34.0 | 0.037 | 3.35 | 0.5435 |
| `Qwen/Qwen2.5-1.5B-Instruct` | 128.8 | 16.37 | 331 | 20.2 | 0.024 | 3.34 | 0.5416 |

The Qwen load time includes the first-time weight download; a second load is a
few seconds.

## Gate G1

**Pass.** The failure threshold was 60 seconds per 300-token document. The
measured generation time is 12–22 seconds at 400 tokens, and detection is
20–40 milliseconds. Peak memory is 3.4 GB, so both models fit on the 24 GB
machine with room for the metric models.

Implication: Tier B is feasible. Generation is the largest local cost, at
roughly 12 hours for 2,400 documents; detection is negligible.

## Findings that affect the harness

1. **MarkLLM's SynthID logits processor requires `top_k <= 0`.** With
   `top_k = 50` it raises
   `RuntimeError: The size of tensor a (50272) must match the size of tensor b (50)`
   at `torch.where(is_repeated, scores, updated_scores)`, because
   `updated_scores` has shape `(batch, top_k)` while `scores` has
   `(batch, vocab_size)`. Generation therefore samples over the full
   distribution with `top_p` only. This is recorded in the generation config and
   in the paper's setup section.

2. **MarkLLM returns a score and a fixed threshold, not a p-value.** The
   detector returns the mean normalised g-value and compares it with
   `threshold = 0.52`. The paper's removal rule needs a p-value at
   `alpha = 0.05`. Week 2 adds an analytic null calibration: under the
   unwatermarked null the g-values are uniform over the sampling table, so the
   mean score has expectation 0.5 and variance `1 / (12 * n_eff)`, where
   `n_eff` is the number of unmasked positions. The one-sided normal p-value is
   validated against 100 unwatermarked documents per generator row.

3. **The watermark detected under the fixed threshold.** For OPT the score was
   0.5435 against a threshold of 0.52; for Qwen 0.5416. This confirms the
   pipeline is generating and detecting a mark, not returning a constant.

## Caveats

- One document per model; no repeated seeds.
- Generation stopped at EOS after 199 and 331 tokens, so the 400-token case is
  extrapolated from tokens per second.
- No batching. Batching will improve detector throughput but is not needed.
- The unwatermarked control was not measured in this spike.


## Throughput at the W2 corpus settings (2026-11-24)

The 200-token minimum and the continuation-only document change the per-document
cost. Measured on the same M5 with `configs/generators.yaml`:

| Row | Documents | Minutes | Seconds per document |
| --- | --- | --- | --- |
| G1 OPT-1.3b | 300 watermarked | 93 | 18.6 |
| G1 OPT-1.3b | 220 unwatermarked | 70 | 19.1 |
| G2 Qwen2.5-1.5B | in progress | — | ~30 |

A document of about 270 words (the median in the G1 corpus) takes 20 seconds at
400 new tokens. Early end-of-sequence no longer produces very short documents:
12 of 300 G1 documents were below 150 tokens, all from degenerate generations
that `min_new_tokens` cannot repair.

Attack calls are the Week 3 bottleneck: the archived hosted attacker took 8–11 seconds per
document for a paraphrase at `reasoning_effort: low`. `efface attack --workers`
applies documents concurrently and shares one tactic instance across threads.

## Batched generation (2026-11-24)

Documents that share a key are generated in one forward pass. The SynthID
processor state is reset per batch, so each sequence starts from a zero
context.

| Row | Sequential | Batch 8 | Batch 16 | Speedup at 8 |
| --- | --- | --- | --- | --- |
| G1 OPT-1.3b | 20.1 s/doc | 6.0 s/doc | 5.3 s/doc | 3.4× |
| G2 Qwen2.5-1.5B | ~30 s/doc | 12.4 s/doc | 11.5 s/doc | ~2.4× |

`configs/generators.yaml` sets `batch_size: 8`. A document's text depends on its
batch position, so the batch size is recorded in every manifest.

### Corpus-level check

The G1 detection corpus (300 documents, batch 8) took 35 minutes, and the G2
corpus took 65 minutes, both including model load. That is 7.0 and 13.0 seconds
per document, matching the benchmark. The same corpora took 93 and about 150
minutes when generated one document at a time.

## GB10 run (2026-11-28)

**Machine:** NVIDIA GB10, 128 GB unified memory, driver 580.173.02, CUDA 13.0.
**Python:** 3.11.15. **torch:** 2.14.1+cu130. **transformers:** 4.57.6.
**MarkLLM:** `0a4fe8c`.

The wheel lists `sm_80` to `sm_120` and no `sm_121` entry. The GB10 reports
compute capability 12.1 and runs the `sm_120` code through CUDA minor-version
compatibility. A matmul and a full generation both ran on the GPU.

| Model | Load (s) | Generate (s) | Tokens | Tokens/s | Detect (s) | Score |
| --- | --- | --- | --- | --- | --- | --- |
| `facebook/opt-1.3b` | 140.7 | 8.31 | 330 | 39.7 | 0.054 | 0.5554 |
| `HuggingFaceTB/SmolLM2-1.7B-Instruct` | 156.9 | 2.21 | 32 | 14.5 | 0.031 | 0.5012 |

The SmolLM2 row is not a throughput measure. `scripts/spike_mps.py` does not
apply `min_new_tokens`, so the instruct model stopped at 32 tokens. The row
settings force 200 tokens. With them, each document held 229 to 337 words. All
six documents of the smoke sample stayed detected under their generating key.

### Corpus

| Row | Documents | Wall clock | Seconds per document | Median tokens | Below 150 tokens |
| --- | --- | --- | --- | --- | --- |
| G1 | 1,200 | 50.5 min | 2.53 | 398 | 8 |

### Metric stack

The ten-pair fixture scored `S = 0.90503507` against the stored `0.90503500`, a
difference of 7e-8. The values reproduce across devices.

### Host overrides

Two host paths belong to root, because the vLLM container mounts them. Host runs
use separate directories.

| Variable | Value | Why |
| --- | --- | --- |
| `HF_HOME` | `$HOME/.cache/huggingface-efface` | `~/.cache/huggingface` is root-owned |
| `TRITON_CACHE_DIR` | `$HOME/.cache/triton-efface` | `~/.triton/cache` is root-owned |

Host runs also unset `PYTHONPATH`. The agent environment exports a Python 3.14
site-packages path, and that path breaks the 3.11 venv.
