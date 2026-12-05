"""Generation through a vLLM server that carries a Gumbel-max watermark.

The server owns the key. This adapter only sends the request and reads the
reply. The ``key`` field on a request records the engine key, so a record
cannot be scored under a key the server does not hold.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from efface.attacks.client import OpenAICompatibleChat
from efface.watermark.base import GeneratedDocument, GenerationRequest


@dataclass
class VllmGumbelGenerator:
    chat: OpenAICompatibleChat
    watermarking: bool = True

    SCHEME = "vllm-gumbel"

    def generate(self, request: GenerationRequest) -> GeneratedDocument:
        choice = self.chat.complete_raw(
            request.prompt,
            seed=request.seed,
            overrides={"watermarking": self.watermarking},
        )
        message = choice.get("message") or {}
        text = message.get("content")
        if not text or not text.strip():
            raise ValueError(f"empty completion for {request.doc_id}")
        return GeneratedDocument(
            request=request,
            text=text,
            token_ids=choice.get("token_ids"),
        )

    def metadata(self) -> dict[str, Any]:
        return {
            "kind": self.SCHEME,
            "model": self.chat.model,
            "base_url": self.chat.base_url,
            "watermarking": self.watermarking,
        }
