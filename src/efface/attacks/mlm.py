"""Masked-language-model infilling.

Operational difference from the self-information rewrite attack: that policy
masks the highest-self-information tokens; this implementation masks a seeded
sample of word positions, which is the weaker variant because it spends the
edit budget at random. One position is masked and filled per call, so the model
always sees exactly one ``<mask>``.
"""

from __future__ import annotations

import random
import threading
from typing import Protocol, runtime_checkable

from efface.attacks.base import register


@runtime_checkable
class Filler(Protocol):
    """Fill texts that contain a single ``<mask>``."""

    def fill(self, texts: list[str]) -> list[str]: ...


# roberta-large has 514 position embeddings. The window leaves room for the
# two special tokens.
MAX_CONTEXT_TOKENS = 510
WINDOW_WORDS = 150
WINDOW_STEP = 20


class RobertaFiller:
    """`roberta-large` masked-LM filler, loaded on first use."""

    def __init__(self, model: str = "roberta-large", device: str | None = None) -> None:
        self.model_name = model
        self.device = device
        self._pipeline = None
        self._lock = threading.Lock()

    def _load(self) -> None:
        if self._pipeline is not None:
            return
        with self._lock:
            if self._pipeline is not None:
                return
            from transformers import pipeline

            # CPU by default. With the detector and the metrics already on MPS,
            # `pipeline` can pick MPS and then fail copying a lazily loaded
            # (meta) model onto the device. CUDA has no such failure, so a
            # caller may opt in explicitly.
            self._pipeline = pipeline(
                "fill-mask",
                model=self.model_name,
                device=0 if self.device == "cuda" else -1,
                top_k=1,
            )

    def fill(self, texts: list[str]) -> list[str]:
        self._load()
        # One torch pipeline is shared by concurrent documents.
        with self._lock:
            return [self._fill(text) for text in texts]

    def _fill(self, text: str) -> str:
        if "<mask>" not in text:
            return text
        words = text.split()
        mask_pos = next(
            (i for i, word in enumerate(words) if "<mask>" in word), None
        )
        if mask_pos is None:
            return text
        if self._fits(text):
            return self._pipeline(text)[0]["sequence"]
        # Fill only a window around the mask, then splice it back. The model
        # sees one mask and a bounded context, and the outer text stays byte
        # identical.
        start = max(0, mask_pos - WINDOW_WORDS)
        end = min(len(words), mask_pos + WINDOW_WORDS + 1)
        while not self._fits(" ".join(words[start:end])) and end - start > 3:
            start = min(mask_pos, start + WINDOW_STEP)
            end = max(mask_pos + 1, end - WINDOW_STEP)
        window = words[start:end]
        # A single pathological token can still exceed the limit after the
        # window shrinks to three words. Bound the window by tokens, keeping
        # the mask inside it.
        bounded = self._bounded(" ".join(window))
        filled = self._pipeline(bounded)[0]["sequence"].split()
        return " ".join(words[:start] + filled + words[end:])

    def _bounded(self, text: str) -> str:
        """Truncate by tokens without dropping the mask."""
        tokenizer = self._pipeline.tokenizer
        ids = tokenizer(text, add_special_tokens=False)["input_ids"]
        if len(ids) <= MAX_CONTEXT_TOKENS:
            return text
        mask_id = tokenizer.mask_token_id
        try:
            mask_index = ids.index(mask_id)
        except ValueError:
            mask_index = None
        if mask_index is None or mask_index < MAX_CONTEXT_TOKENS:
            ids = ids[:MAX_CONTEXT_TOKENS]
        else:
            ids = ids[max(0, mask_index - 400) : mask_index + 100]
        return tokenizer.decode(ids)

    def _fits(self, text: str) -> bool:
        tokenizer = self._pipeline.tokenizer
        tokens = tokenizer(text, add_special_tokens=False)["input_ids"]
        return len(tokens) <= MAX_CONTEXT_TOKENS


@register
class MaskedLMInfill:
    """Mask a fraction of word positions and let a masked LM fill them."""

    name = "mlm_infill"
    default_intensity = 0.15

    def __init__(self, filler: Filler) -> None:
        self.filler = filler

    def apply(self, text: str, *, intensity: float = 0.15, seed: int = 0) -> str:
        words = text.split()
        if len(words) < 2:
            return text
        rng = random.Random(seed)
        count = max(1, round(len(words) * intensity))
        positions = sorted(rng.sample(range(len(words)), min(count, len(words))))

        current = text
        for position in positions:
            current_words = current.split()
            if position >= len(current_words):
                continue
            masked = list(current_words)
            masked[position] = "<mask>"
            filled = self.filler.fill([" ".join(masked)])
            if filled:
                current = filled[0]
        return current
