"""The vLLM Gumbel adapter, stubbed at the HTTP boundary."""

from __future__ import annotations

import json

import pytest

from efface.attacks import client as chat_client
from efface.watermark.base import GenerationRequest


class _FakeResponse:
    def __init__(self, payload: dict) -> None:
        self._payload = payload

    def read(self) -> bytes:
        return json.dumps(self._payload).encode("utf-8")

    def __enter__(self) -> _FakeResponse:
        return self

    def __exit__(self, *exc_info) -> bool:
        return False


def _reply(text: str, token_ids: list[int] | None = None) -> dict:
    choice: dict = {"message": {"content": text}}
    if token_ids is not None:
        choice["token_ids"] = token_ids
    return {"choices": [choice]}


def test_generator_reads_text_and_token_ids(monkeypatch):
    from efface.watermark.vllm_gumbel import VllmGumbelGenerator

    seen: dict = {}

    def fake_urlopen(request, timeout=None):
        seen["body"] = json.loads(request.data.decode("utf-8"))
        return _FakeResponse(_reply("a document", [7, 8, 9]))

    monkeypatch.setattr(chat_client.urllib.request, "urlopen", fake_urlopen)
    chat = chat_client.OpenAICompatibleChat(
        base_url="http://127.0.0.1:8002/v1",
        api_key="local",
        model="smollm",
        temperature=0.7,
        extra_body={"top_p": 0.9, "return_token_ids": True},
    )
    generator = VllmGumbelGenerator(chat=chat, watermarking=True)
    request = GenerationRequest(
        doc_id="d1", prompt="p", key=42, model="smollm", scheme="vllm-gumbel"
    )

    document = generator.generate(request)

    assert document.text == "a document"
    assert document.token_ids == [7, 8, 9]
    assert seen["body"]["watermarking"] is True
    assert seen["body"]["return_token_ids"] is True


def test_control_generation_asks_for_no_watermark(monkeypatch):
    from efface.watermark.vllm_gumbel import VllmGumbelGenerator

    seen: dict = {}

    def fake_urlopen(request, timeout=None):
        seen["body"] = json.loads(request.data.decode("utf-8"))
        return _FakeResponse(_reply("plain", [1]))

    monkeypatch.setattr(chat_client.urllib.request, "urlopen", fake_urlopen)
    chat = chat_client.OpenAICompatibleChat(
        base_url="http://127.0.0.1:8002/v1", api_key="local", model="smollm"
    )
    generator = VllmGumbelGenerator(chat=chat, watermarking=False)
    request = GenerationRequest(
        doc_id="d1", prompt="p", key=42, model="smollm", scheme="vllm-gumbel"
    )

    generator.generate(request)

    assert seen["body"]["watermarking"] is False


def test_generator_rejects_an_empty_reply(monkeypatch):
    from efface.watermark.vllm_gumbel import VllmGumbelGenerator

    def fake_urlopen(request, timeout=None):
        return _FakeResponse(_reply("   "))

    monkeypatch.setattr(chat_client.urllib.request, "urlopen", fake_urlopen)
    chat = chat_client.OpenAICompatibleChat(
        base_url="http://127.0.0.1:8002/v1", api_key="local", model="smollm"
    )
    generator = VllmGumbelGenerator(chat=chat)
    request = GenerationRequest(
        doc_id="d1", prompt="p", key=42, model="smollm", scheme="vllm-gumbel"
    )

    with pytest.raises(ValueError, match="empty completion"):
        generator.generate(request)


def test_detector_maps_the_reply(monkeypatch):
    from efface.detect.vllm_gumbel import VllmGumbelDetector

    def fake_urlopen(request, timeout=None):
        assert request.full_url.endswith("/detect")
        return _FakeResponse(
            {
                "score": 812.5,
                "p_value": 1.2e-9,
                "num_scored_tokens": 401,
                "is_watermarked": True,
            }
        )

    monkeypatch.setattr(
        "efface.detect.vllm_gumbel.urllib.request.urlopen", fake_urlopen
    )
    detector = VllmGumbelDetector(base_url="http://127.0.0.1:8012", expected_key=42)

    score = detector.score("some text", 42)

    assert score.pvalue == pytest.approx(1.2e-9)
    assert score.score == pytest.approx(812.5)
    assert score.n_eff == 401
    assert score.detector == "vllm-gumbel"
    assert score.verdict is None


def test_detector_refuses_a_key_the_server_does_not_hold():
    from efface.detect.vllm_gumbel import VllmGumbelDetector

    detector = VllmGumbelDetector(base_url="http://127.0.0.1:8012", expected_key=42)

    with pytest.raises(ValueError, match="engine key"):
        detector.score("text", 3)
