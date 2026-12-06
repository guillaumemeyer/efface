"""Detector client for vLLM's reference watermark detection server.

The server holds one engine key and one tokenizer. Start it with the tokenizer
and the key that the generating server used. A record whose key differs from
the server key cannot be scored, so this client refuses it.
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from dataclasses import dataclass

from efface.detect.base import DetectorScore


@dataclass
class VllmGumbelDetector:
    base_url: str
    expected_key: int
    timeout: float = 120.0
    retries: int = 5

    NAME = "vllm-gumbel"

    def __post_init__(self) -> None:
        self.base_url = self.base_url.rstrip("/")

    def score(self, text: str, key: int) -> DetectorScore:
        if int(key) != int(self.expected_key):
            raise ValueError(
                f"record key {key} is not the engine key {self.expected_key}"
            )
        body = json.dumps({"text": text}).encode("utf-8")
        request = urllib.request.Request(
            f"{self.base_url}/detect",
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        last_error: Exception | None = None
        for attempt in range(self.retries):
            try:
                with urllib.request.urlopen(request, timeout=self.timeout) as response:
                    data = json.loads(response.read().decode("utf-8"))
                return DetectorScore(
                    pvalue=float(data["p_value"]),
                    score=float(data["score"]),
                    key=int(key),
                    detector=self.NAME,
                    n_eff=int(data["num_scored_tokens"]),
                )
            except (
                urllib.error.URLError,
                KeyError,
                json.JSONDecodeError,
                ValueError,
            ) as error:
                last_error = error
                time.sleep(min(30.0, 1.0 * 2**attempt))
        raise RuntimeError(
            f"watermark detection failed after {self.retries} attempts: {last_error}"
        ) from last_error
