"""Hosted Mistral generation and detection, stubbed at the HTTP boundary."""

from __future__ import annotations

import json

from efface.attacks import client as chat_client


class _FakeResponse:
    def __init__(self, payload: dict) -> None:
        self._payload = payload

    def read(self) -> bytes:
        return json.dumps(self._payload).encode("utf-8")

    def __enter__(self) -> _FakeResponse:
        return self

    def __exit__(self, *exc_info) -> bool:
        return False


def test_reasoning_chunks_are_joined_into_text(monkeypatch):
    from efface.watermark.base import GenerationRequest
    from efface.watermark.mistral_api import MistralGenerator

    def fake_urlopen(request, timeout=None):
        body = {
            "choices": [
                {
                    "message": {
                        "content": [
                            {"type": "thinking", "thinking": "hmm"},
                            {"type": "text", "text": "final answer"},
                        ]
                    }
                }
            ]
        }
        return _FakeResponse(body)

    monkeypatch.setattr(chat_client.urllib.request, "urlopen", fake_urlopen)
    chat = chat_client.OpenAICompatibleChat(
        base_url="https://api.mistral.ai/v1", api_key="k", model="mistral-small-2603"
    )
    generator = MistralGenerator(chat=chat, watermarking=True)
    request = GenerationRequest(
        doc_id="d1",
        prompt="p",
        key=0,
        model="mistral-small-2603",
        scheme="mistral-keyrings",
    )

    assert generator.generate(request).text == "final answer"


def test_detector_drops_a_trailing_v1_from_the_base_url():
    from efface.detect.mistral_api import MistralDetector

    detector = MistralDetector(base_url="https://api.mistral.ai/v1", api_key="k")
    assert detector.base_url == "https://api.mistral.ai"


def test_detector_maps_the_three_verdicts(monkeypatch):
    from efface.detect.mistral_api import MistralDetector

    seen: dict = {}

    def fake_urlopen(request, timeout=None):
        seen["url"] = request.full_url
        seen["body"] = json.loads(request.data.decode("utf-8"))
        verdict = seen.get("verdict", "true")
        return _FakeResponse(
            {
                "watermarked": verdict,
                "watermarked_reason": None,
                "metadata_valid": None,
                "metadata_reason": "Not file, text watermark detection",
            }
        )

    monkeypatch.setattr(
        "efface.detect.mistral_api.urllib.request.urlopen", fake_urlopen
    )
    detector = MistralDetector(base_url="https://api.mistral.ai", api_key="k")

    seen["verdict"] = "true"
    assert detector.score("t", 0).verdict == "watermarked"
    seen["verdict"] = "false"
    assert detector.score("t", 0).verdict == "not_watermarked"
    seen["verdict"] = None
    assert detector.score("t", 0).verdict == "undecided"
    assert seen["url"].endswith("/v1/watermarking/detect")
    assert seen["body"] == {"text": "t"}
