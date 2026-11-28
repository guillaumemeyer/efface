# Models used in this study

Every model runs on the same machine. Two listen on HTTP through vLLM, and the
rest load inside the Python process that needs them. The identifiers below are
the pinned values in `configs/`. `docs/ethics.md` holds the licence assessment.

## The table

| Model | Role | Runs in | Licence | Pin |
| --- | --- | --- | --- | --- |
| `facebook/opt-1.3b` | G1 generator | transformers, in-process | OPT-175B licence, research only | `configs/generators.yaml` |
| `HuggingFaceTB/SmolLM2-1.7B-Instruct` | G2 generator | transformers, in-process | Apache-2.0 | `configs/generators.yaml` |
| `nvidia/Qwen3.6-35B-A3B-NVFP4` | Search attacker: every model-backed tactic and the intensity sweep | vLLM, port 8000 | Apache-2.0 | `1355db6a` |
| `mistralai/Mistral-Nemo-Instruct-2407` | Second attacker: the held-out ablation | vLLM, port 8001 | Apache-2.0 | `04d8a905` |
| `roberta-large` | Masked-LM filler for `mlm_infill`, and the BERTScore encoder | transformers, in-process | MIT | model name |
| `Unbabel/wmt22-comet-da` | COMET, one half of the composite \(S\) | transformers, in-process | check the model card | model name |
| `BLEURT-20` | BLEURT, reported only | transformers, in-process | check the model card | model name |
| MarkLLM SynthID | Detector: keyed g-values and the p-value | in-process, MarkLLM | Apache-2.0 | commit `0a4fe8c` |

`roberta-large` appears twice with two jobs. The filler replaces masked spans.
The encoder scores similarity. They share weights but not code paths.

## Why these roles

- **One attacker per chain.** Every step of a chain calls the same model, so a
  chain's result belongs to the tactic order, not to a model switch.
- **Search and ablation use different models.** The search spends the calls, so
  it uses the model that costs nothing per call. The ablation spends a few
  thousand calls, so it can afford a second family. A second family is what
  makes the ablation a transfer test.
- **Four families, no overlap.** G1 generates with OPT, G2 with SmolLM2, the
  search attacks with Qwen, and the ablation attacks with Mistral. The family
  rule in the paper holds for both generator rows.

## Serving

```sh
# search attacker, always on
docker compose up -d vllm

# ablation attacker, only for the held-out re-run
docker compose --profile ablation up -d vllm-ablation
```

The harness reads four variables. `QWEN_*` points at port 8000 and `MISTRAL_*`
at port 8001. Both servers use the same key, `VLLM_API_KEY` in `~/.env`.

| Variable | Value |
| --- | --- |
| `QWEN_BASE_URL` | `http://localhost:8000/v1` |
| `QWEN_API_KEY` | `$VLLM_API_KEY` |
| `MISTRAL_BASE_URL` | `http://localhost:8001/v1` |
| `MISTRAL_API_KEY` | `$VLLM_API_KEY` |

Qwen3 thinks by default. The client sends
`chat_template_kwargs: {enable_thinking: false}` from
`configs/attackers.yaml`, because a thinking reply puts the text in
`reasoning_content` and leaves `content` empty. A reply with no `content` raises
`EmptyCompletionError` and stops the call.

## Two precision conditions

The search attacker runs `nvfp4`. The ablation attacker runs `bf16`. Record the
served precision in the run manifest, because a quantized model is a different
model from its bf16 parent.

## Cost

Both models are local, so the marginal cost of a call is zero. The bill is wall
clock and electricity. `docs/budget.md` gives the call counts and the hours.
