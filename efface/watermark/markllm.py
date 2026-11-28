"""MarkLLM SynthID generation adapter.

The backend is loaded lazily: importing this module costs nothing, and the
MarkLLM checkout, torch, and the model weights are touched only when a
generation request arrives. That keeps the test suite and the CLI importable
on a machine without the stack installed.

See `docs/perf.md` for the two MarkLLM behaviours this adapter works around:
the SynthID logits processor requires ``top_k <= 0``, and generation is
sampled with ``top_p`` only.
"""

from __future__ import annotations

import hashlib
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any, Protocol

from efface.watermark.base import GeneratedDocument, GenerationRequest

# MarkLLM's SynthID config carries a fixed 30-entry key array and hashes every
# generation with all of it. Per-document keys are therefore key *arrays*
# derived from one master seed and the key id; the derivation is recorded with
# the document so the detector can rebuild the same array.
KEY_LENGTH = 30
KEY_DERIVATION = "sha256('<seed>:<key>:<index>') mod <table_size>"


def derive_keys(
    *,
    seed: int,
    key: int,
    length: int = KEY_LENGTH,
    table_size: int = 65536,
) -> list[int]:
    """Deterministic key array for one (seed, key id) pair."""
    if length < 1:
        raise ValueError("length must be positive")
    if table_size < 2:
        raise ValueError("table_size must be at least 2")
    return [
        int.from_bytes(hashlib.sha256(f"{seed}:{key}:{index}".encode()).digest()[:8], "big")
        % table_size
        for index in range(length)
    ]


def pick_device(*, cuda: bool, mps: bool) -> str:
    """The first available accelerator, else the CPU."""
    if cuda:
        return "cuda"
    if mps:
        return "mps"
    return "cpu"


class Backend(Protocol):
    """Anything that can turn a prompt into watermarked text under a key."""

    def generate(self, prompt: str, *, key: int, seed: int, request: GenerationRequest) -> str: ...

    def metadata(self) -> dict[str, Any]: ...


class MarkLLMBackend:
    """Load one open-weight model with the MarkLLM SynthID scheme."""

    def __init__(
        self,
        *,
        markllm_dir: str | Path,
        model: str,
        revision: str | None = None,
        device: str | None = None,
        key_seed: int = 20261117,
        table_size: int = 65536,
    ) -> None:
        self.markllm_dir = Path(markllm_dir).expanduser().resolve()
        self.model = model
        self.revision = revision
        self.device = device
        self.key_seed = key_seed
        self.table_size = table_size
        self._loaded = False
        self._by_key: dict[int, Any] = {}
        self._tokenizer: Any = None
        self._device: str | None = None

    def _load(self) -> None:
        if self._loaded:
            return
        scheme_file = self.markllm_dir / "watermark" / "synthid" / "synthid.py"
        if not scheme_file.exists():
            raise FileNotFoundError(f"MarkLLM checkout not found at {self.markllm_dir}")
        sys.path.insert(0, str(self.markllm_dir))

        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer
        from utils.transformers_config import TransformersConfig
        from watermark.synthid.synthid import SynthID, SynthIDConfig

        self._device = self.device or pick_device(
            cuda=torch.cuda.is_available(),
            mps=torch.backends.mps.is_available(),
        )
        self._tokenizer = AutoTokenizer.from_pretrained(self.model, revision=self.revision)
        model = AutoModelForCausalLM.from_pretrained(self.model, revision=self.revision)
        model.to(self._device)
        model.eval()

        config = TransformersConfig(
            model=model,
            tokenizer=self._tokenizer,
            device=self._device,
            max_new_tokens=400,
            do_sample=True,
            temperature=0.7,
            top_p=0.9,
        )
        self._config_class = SynthIDConfig
        self._transformers_config = config
        self._synthid_class = SynthID
        self._synthid_path = str(self.markllm_dir / "config" / "SynthID.json")
        self._torch = torch
        self._loaded = True

    def scheme_for(self, key: int) -> Any:
        """One SynthID instance per key array; the model is shared.

        Loads the model on first use, so a detector can be handed a backend
        without a separate warm-up call.
        """
        self._load()
        scheme = self._by_key.get(key)
        if scheme is None:
            keys = derive_keys(
                seed=self.key_seed, key=key, table_size=self.table_size
            )
            # SynthID.__init__ drops **kwargs, so the key array is applied on
            # the config object and the scheme is built from that config.
            scheme_config = self._config_class(
                self._synthid_path, self._transformers_config, keys=keys
            )
            scheme = self._synthid_class(scheme_config)
            self._by_key[key] = scheme
        return scheme

    def _reset_processor(self, scheme: Any) -> None:
        """Start every document with a fresh watermark context.

        MarkLLM keeps the logits processor's tournament context on the scheme
        instance. Reusing one scheme for many documents would condition
        document *n* on the tail of document *n-1* and carry its repetition
        history into a new text. A fresh state per generation is what the
        reference usage gets by constructing a new scheme each time.
        """
        processor = getattr(scheme, "logits_processor", None)
        if processor is not None:
            processor.state = None

    def _apply_generation_settings(self, config: Any, request: GenerationRequest) -> None:
        """Write request settings into the dict MarkLLM actually reads.

        MarkLLM passes ``config.gen_kwargs`` to ``generate``; attributes such as
        ``config.max_new_tokens`` are ignored. The TransformersConfig built at
        load time seeds this dict, and every request overwrites it.
        """
        config.gen_kwargs.update(
            {
                "max_new_tokens": request.max_new_tokens,
                "temperature": request.temperature,
                "top_p": request.top_p,
            }
        )
        if request.min_new_tokens:
            # The 150-token floor would otherwise discard a large share of
            # short generations whose EOS arrives early.
            config.gen_kwargs["min_new_tokens"] = request.min_new_tokens

    def _decode_continuation(self, scheme: Any, generated: Any, prompt_tokens: int) -> str:
        """Decode the new tokens only.

        The stored document is the continuation, so an attack never rewrites
        the instruction that produced it and the detector counts generated
        positions.
        """
        config = scheme.config
        return config.generation_tokenizer.decode(
            generated[0][prompt_tokens:], skip_special_tokens=True
        ).strip()

    def generate(
        self, prompt: str, *, key: int, seed: int, request: GenerationRequest
    ) -> str:
        self._load()
        scheme = self.scheme_for(key)
        config = scheme.config
        self._apply_generation_settings(config, request)
        self._reset_processor(scheme)
        self._torch.manual_seed(seed)
        if self._device == "mps":
            self._torch.mps.manual_seed(seed)
        encoded = config.generation_tokenizer(
            prompt, return_tensors="pt", add_special_tokens=True
        ).to(config.device)
        from transformers import LogitsProcessorList

        generated = config.generation_model.generate(
            **encoded,
            logits_processor=LogitsProcessorList([scheme.logits_processor]),
            **config.gen_kwargs,
        )
        return self._decode_continuation(scheme, generated, encoded["input_ids"].shape[1])

    def generate_many(self, requests: Sequence[GenerationRequest]) -> list[str]:
        """Generate a batch that shares one key and one decoding setting.

        Batching amortises the model's weight reads over several prompts. The
        SynthID processor's state is reset once per batch, so every sequence
        starts from a zero context, as in single generation. Documents in a
        batch share one RNG stream, so a document's text is a function of its
        position in the batch as well as its seed; the manifest records the
        batch size and the corpus order is fixed by the prompt file.
        """
        if not requests:
            return []
        key = requests[0].key
        if any(request.key != key for request in requests):
            raise ValueError("a batch must share one watermark key")
        settings = {
            (request.max_new_tokens, request.min_new_tokens, request.temperature, request.top_p)
            for request in requests
        }
        if len(settings) != 1:
            raise ValueError("a batch must share one decoding setting")
        if len({request.seed for request in requests}) != 1:
            raise ValueError("a batch must share one seed")

        self._load()
        scheme = self.scheme_for(key)
        config = scheme.config
        first = requests[0]
        self._apply_generation_settings(config, first)
        self._reset_processor(scheme)
        self._torch.manual_seed(first.seed)
        if self._device == "mps":
            self._torch.mps.manual_seed(first.seed)
        tokenizer = config.generation_tokenizer
        tokenizer.padding_side = "left"
        if tokenizer.pad_token is None:
            tokenizer.pad_token = tokenizer.eos_token
        encoded = tokenizer(
            [request.prompt for request in requests],
            return_tensors="pt",
            padding=True,
            add_special_tokens=True,
        ).to(config.device)
        from transformers import LogitsProcessorList

        generated = config.generation_model.generate(
            **encoded,
            logits_processor=LogitsProcessorList([scheme.logits_processor]),
            **config.gen_kwargs,
        )
        width = encoded["input_ids"].shape[1]
        return [
            tokenizer.decode(row[width:], skip_special_tokens=True).strip()
            for row in generated
        ]

    def generate_unwatermarked(
        self, prompt: str, *, key: int, seed: int, request: GenerationRequest
    ) -> str:
        """Same model and decoding, no logits processor. For null calibration."""
        self._load()
        scheme = self.scheme_for(key)
        config = scheme.config
        self._apply_generation_settings(config, request)
        self._reset_processor(scheme)
        self._torch.manual_seed(seed)
        if self._device == "mps":
            self._torch.mps.manual_seed(seed)
        encoded = config.generation_tokenizer(
            prompt, return_tensors="pt", add_special_tokens=True
        ).to(config.device)
        generated = config.generation_model.generate(**encoded, **config.gen_kwargs)
        return self._decode_continuation(scheme, generated, encoded["input_ids"].shape[1])

    def metadata(self) -> dict[str, Any]:
        return {
            "kind": "markllm-synthid",
            "markllm_dir": str(self.markllm_dir),
            "model": self.model,
            "revision": self.revision,
            "device": self._device or self.device,
            "key_seed": self.key_seed,
            "key_length": KEY_LENGTH,
            "key_table_size": self.table_size,
            "key_derivation": KEY_DERIVATION,
        }


class WatermarkGenerator:
    """`Generator` protocol implementation over a backend."""

    def __init__(self, backend: Backend) -> None:
        self.backend = backend

    def generate(self, request: GenerationRequest) -> GeneratedDocument:
        text = self.backend.generate(
            request.prompt, key=request.key, seed=request.seed, request=request
        )
        return GeneratedDocument(request=request, text=text)

    def generate_many(self, requests: Sequence[GenerationRequest]) -> list[GeneratedDocument]:
        batch = getattr(self.backend, "generate_many", None)
        if batch is None:
            return [self.generate(request) for request in requests]
        texts = batch(requests)
        return [
            GeneratedDocument(request=request, text=text)
            for request, text in zip(requests, texts, strict=True)
        ]

    def metadata(self) -> dict[str, Any]:
        return self.backend.metadata()
