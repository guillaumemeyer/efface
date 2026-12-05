#!/usr/bin/env bash
# Two containers: one generates with the Gumbel watermark, one detects it.
# The tokenizer, key, and context width must agree across both.
#
# Measured on 2026-12-04 on the GB10, with the two existing vLLM servers
# running: first start 6.5 minutes because torch.compile runs cold, warm start
# under 2 minutes, 2.1 GiB of host memory, about 4 s per 500-token document.
set -euo pipefail

MODEL="${MODEL:-HuggingFaceTB/SmolLM2-1.7B-Instruct}"
REVISION="${REVISION:-31b70e2e869a7173562077fd711b654946d38674}"
KEY="${KEY:-42}"
CONTEXT_WIDTH="${CONTEXT_WIDTH:-3}"
IMAGE="${IMAGE:-vllm/vllm-openai:nightly}"
HF_CACHE="${HF_HOME:-$HOME/.cache/huggingface}"
COMPILE_CACHE="${COMPILE_CACHE:-$HOME/.cache/vllm-compile}"
GEN_PORT="${GEN_PORT:-8002}"
DETECT_PORT="${DETECT_PORT:-8012}"

mkdir -p "$COMPILE_CACHE"
docker rm -f efface-wm-gen efface-wm-detect >/dev/null 2>&1 || true

docker run -d --name efface-wm-gen --gpus all --network host --ipc host \
  -v "$HF_CACHE:/root/.cache/huggingface" \
  -v "$COMPILE_CACHE:/root/.cache/vllm" \
  -e NVIDIA_DISABLE_REQUIRE=1 \
  "$IMAGE" "$MODEL" --revision "$REVISION" \
  --served-model-name smollm2-wm \
  --max-model-len 4096 \
  --gpu-memory-utilization 0.12 \
  --watermark-config "{\"algorithm\":\"gumbel\",\"key\":$KEY,\"context_width\":$CONTEXT_WIDTH}" \
  --port "$GEN_PORT"

# The detector script has no --revision flag. It loads the tokenizer through
# the hub, so HF_HUB_OFFLINE must stay 0 even when the weights are cached.
docker run -d --name efface-wm-detect --network host \
  -v "$HF_CACHE:/root/.cache/huggingface" \
  -v "$PWD/examples:/examples:ro" \
  -e HF_HUB_OFFLINE=0 -e NVIDIA_DISABLE_REQUIRE=1 \
  --entrypoint python3 "$IMAGE" \
  /examples/watermark_detection_server.py \
  --tokenizer "$MODEL" --key "$KEY" --context-width "$CONTEXT_WIDTH" \
  --p-value-threshold 0.05 --port "$DETECT_PORT"

echo "generation on :$GEN_PORT, detection on :$DETECT_PORT"
