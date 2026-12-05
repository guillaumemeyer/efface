"""Detector client for the hosted Mistral watermark detection API.

The API returns a decision, not a p-value. The threshold is internal and not
published. Detection is not billed, but the endpoint rate-limits, so calls are
retried with backoff.
"""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass

from efface.detect.base import DetectorScore

_VERDICT = {"true": "watermarked", "false": "not_watermarked"}


@dataclass
class MistralDetector:
    base_url: str
    api_key: str
    timeout: float = 120.0
    retries: int = 8

    NAME = "mistral-watermark-api"

    def __post_init__(self) -> None:
        self.base_url = self.base_url.rstrip("/")
        # MISTRAL_API_BASE_URL points at the chat API, which ends in /v1.
        # The detector route is /v1/watermarking/detect from the host root.
        if self.base_url.endswith("/v1"):
            self.base_url = self.base_url[: -len("/v1")].rstrip("/")

    def score(self, text: str, key: int) -> DetectorScore:
        body = json.dumps({"text": text}).encode("utf-8")
        request = urllib.request.Request(
            f"{self.base_url}/v1/watermarking/detect",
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
                raw = data.get("watermarked")
                verdict = _VERDICT.get(str(raw).lower(), "undecided")
                return DetectorScore(
                    pvalue=None,
                    score=None,
                    key=int(key),
                    detector=self.NAME,
                    verdict=verdict,
                    metadata={"reason": data.get("watermarked_reason")},
                )
            except urllib.error.HTTPError as error:
                if error.code in (401, 403):
                    raise RuntimeError(
                        f"the Mistral key is missing or revoked (HTTP {error.code})"
                    ) from error
                last_error = error
                # The detection endpoint rate-limits long texts. Back off
                # harder on 429 and honour Retry-After when it is present.
                if error.code == 429:
                    retry_after = error.headers.get("Retry-After") if error.headers else None
                    wait = float(retry_after) if retry_after else 5.0 * 2**attempt
                    time.sleep(min(120.0, max(5.0, wait)))
                else:
                    time.sleep(min(30.0, 1.0 * 2**attempt))
            except (
                urllib.error.URLError,
                KeyError,
                json.JSONDecodeError,
                ValueError,
            ) as error:
                last_error = error
                time.sleep(min(30.0, 1.0 * 2**attempt))
        raise RuntimeError(
            f"mistral detection failed after {self.retries} attempts: {last_error}"
        ) from last_error


def build_mistral_detector(row: dict) -> MistralDetector:
    provider = row["provider"]
    api_key = os.environ.get(provider["api_key_env"])
    if not api_key:
        raise RuntimeError(f"{provider['api_key_env']} must be set")
    return MistralDetector(
        base_url=os.environ.get(provider["base_url_env"], "https://api.mistral.ai"),
        api_key=api_key,
    )
