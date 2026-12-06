"""OpenAI-compatible chat client for the model-backed tactics.

No third-party HTTP dependency: the request is one JSON POST. The provider's
snapshot and endpoint are recorded in the run manifest by the caller; this
class only carries the model id and sampling settings.
"""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any


class PaymentRequiredError(RuntimeError):
    """The provider account cannot pay for more calls (HTTP 402)."""


class EmptyCompletionError(RuntimeError):
    """The provider returned no text. Thinking mode is the usual cause."""


@dataclass
class OpenAICompatibleChat:
    base_url: str
    api_key: str
    model: str
    temperature: float = 0.9
    timeout: float = 120.0
    system: str | None = None
    reasoning_effort: str | None = None
    extra_body: dict[str, Any] | None = None
    max_tokens: int | None = None
    retries: int = 5
    # Some providers reject unknown fields, and not all accept `seed`.
    send_seed: bool = True

    def __post_init__(self) -> None:
        self.base_url = self.base_url.rstrip("/")

    @classmethod
    def from_env(
        cls, *, base_url_env: str, api_key_env: str, model: str, **kwargs
    ) -> OpenAICompatibleChat:
        base_url = os.environ.get(base_url_env)
        api_key = os.environ.get(api_key_env)
        if not base_url or not api_key:
            raise RuntimeError(f"{base_url_env} and {api_key_env} must be set")
        return cls(base_url=base_url, api_key=api_key, model=model, **kwargs)

    def complete(
        self, prompt: str, *, seed: int = 0, max_tokens: int | None = None
    ) -> str:
        overrides = None if max_tokens is None else {"max_tokens": int(max_tokens)}
        choice = self.complete_raw(prompt, seed=seed, overrides=overrides)
        message = choice["message"]
        content = message.get("content")
        if not content or not content.strip():
            if message.get("reasoning_content"):
                raise EmptyCompletionError(
                    "empty completion: the provider returned"
                    " reasoning_content only. Disable thinking mode"
                    " with extra_body."
                )
            raise ValueError("empty completion")
        return content

    def complete_raw(
        self,
        prompt: str,
        *,
        seed: int = 0,
        overrides: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Return the first choice, so callers can read `token_ids`."""
        messages = []
        if self.system:
            messages.append({"role": "system", "content": self.system})
        messages.append({"role": "user", "content": prompt})
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "temperature": self.temperature,
        }
        if self.send_seed:
            payload["seed"] = seed
        if self.extra_body:
            for reserved in ("model", "messages"):
                if reserved in self.extra_body:
                    raise ValueError(f"extra_body must not set {reserved!r}")
            payload.update(self.extra_body)
        if self.max_tokens is not None:
            payload["max_tokens"] = int(self.max_tokens)
        if overrides:
            for reserved in ("model", "messages"):
                if reserved in overrides:
                    raise ValueError(f"overrides must not set {reserved!r}")
            payload.update(overrides)
        if self.reasoning_effort:
            payload["reasoning_effort"] = self.reasoning_effort
        body = json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(
            f"{self.base_url}/chat/completions",
            data=body,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            },
            method="POST",
        )
        last_error: Exception | None = None
        for attempt in range(self.retries):
            try:
                with urllib.request.urlopen(request, timeout=self.timeout) as response:
                    data = json.loads(response.read().decode("utf-8"))
                return data["choices"][0]
            except urllib.error.HTTPError as error:
                if error.code == 402:
                    # Retrying cannot help, and continuing would fill the run
                    # with zero-removal rows.
                    raise PaymentRequiredError(
                        "provider balance exhausted (HTTP 402)"
                    ) from error
                last_error = error
                time.sleep(min(30.0, 1.0 * 2**attempt))
            except (
                urllib.error.URLError,
                KeyError,
                json.JSONDecodeError,
                ValueError,
            ) as error:
                last_error = error
                # A rate-limited or transient failure is retried with backoff;
                # a pool of workers would otherwise hammer the endpoint.
                # Rate limits can outlast a short backoff; five attempts at
                # up to 30 s each cover a transient provider window.
                time.sleep(min(30.0, 1.0 * 2**attempt))
        raise RuntimeError(
            f"chat completion failed after {self.retries} attempts: {last_error}"
        ) from last_error
