"""Generation and detection through the hosted Mistral API.

The API is stateless. Watermarking is a request field, so the control set is
the same call with the field set to false. There is no key to hold, and the
detector returns a decision rather than a test statistic.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any

from efface.attacks.client import OpenAICompatibleChat
from efface.watermark.base import GeneratedDocument, GenerationRequest


def _text_of(content: Any) -> str:
    """Mistral returns a string, or a list of typed chunks for reasoners."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(
            chunk.get("text", "")
            for chunk in content
            if isinstance(chunk, dict) and chunk.get("type") == "text"
        )
    return ""


@dataclass
class MistralGenerator:
    chat: OpenAICompatibleChat
    watermarking: bool = True

    SCHEME = "mistral-keyrings"

    def generate(self, request: GenerationRequest) -> GeneratedDocument:
        choice = self.chat.complete_raw(
            request.prompt,
            seed=request.seed,
            overrides={"watermarking": self.watermarking},
        )
        text = _text_of((choice.get("message") or {}).get("content"))
        if not text.strip():
            raise ValueError(f"empty completion for {request.doc_id}")
        return GeneratedDocument(request=request, text=text)

    def metadata(self) -> dict[str, Any]:
        return {
            "kind": self.SCHEME,
            "model": self.chat.model,
            "base_url": self.chat.base_url,
            "watermarking": self.watermarking,
        }


def build_mistral_generator(row: dict, *, unwatermarked: bool) -> MistralGenerator:
    provider = row["provider"]
    api_key = os.environ.get(provider["api_key_env"])
    if not api_key:
        raise RuntimeError(f"{provider['api_key_env']} must be set")
    chat = OpenAICompatibleChat(
        base_url=os.environ.get(provider["base_url_env"], "https://api.mistral.ai/v1"),
        api_key=api_key,
        model=row["model"],
        temperature=float(row.get("temperature", 0.7)),
        timeout=float(row.get("timeout", 300.0)),
        max_tokens=row.get("max_new_tokens"),
        extra_body={"top_p": float(row.get("top_p", 0.9))},
        send_seed=False,
    )
    return MistralGenerator(chat=chat, watermarking=not unwatermarked)
