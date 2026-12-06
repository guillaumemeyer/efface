"""Tests for the OpenAI-compatible client.

The provider is stubbed at ``urllib.request.urlopen``, so no network is used.
"""

from __future__ import annotations

import json

import pytest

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


def _reply(content: str | None, reasoning: str | None = None) -> dict:
    message: dict = {"content": content}
    if reasoning is not None:
        message["reasoning_content"] = reasoning
    return {"choices": [{"message": message}]}


def _client(**kwargs) -> chat_client.OpenAICompatibleChat:
    return chat_client.OpenAICompatibleChat(
        base_url="http://127.0.0.1:8000/v1",
        api_key="local",
        model="qwen-test",
        **kwargs,
    )


def test_extra_body_is_merged_into_the_payload(monkeypatch):
    seen: dict = {}

    def fake_urlopen(request, timeout=None):
        seen["body"] = json.loads(request.data.decode("utf-8"))
        return _FakeResponse(_reply("rewritten text"))

    monkeypatch.setattr(chat_client.urllib.request, "urlopen", fake_urlopen)
    chat = _client(extra_body={"chat_template_kwargs": {"enable_thinking": False}})

    assert chat.complete("hello", seed=7) == "rewritten text"
    assert seen["body"]["chat_template_kwargs"] == {"enable_thinking": False}
    assert seen["body"]["seed"] == 7
    assert seen["body"]["model"] == "qwen-test"


def test_extra_body_cannot_replace_model_or_messages(monkeypatch):
    def fake_urlopen(request, timeout=None):
        return _FakeResponse(_reply("unused"))

    monkeypatch.setattr(chat_client.urllib.request, "urlopen", fake_urlopen)

    with pytest.raises(ValueError, match="extra_body"):
        _client(extra_body={"model": "other-model"}).complete("hello")


def test_reasoning_only_reply_fails_fast_and_names_thinking(monkeypatch):
    def fake_urlopen(request, timeout=None):
        return _FakeResponse(_reply(None, reasoning="Let me think about that."))

    monkeypatch.setattr(chat_client.urllib.request, "urlopen", fake_urlopen)
    sleeps: list[float] = []
    monkeypatch.setattr(chat_client.time, "sleep", sleeps.append)

    with pytest.raises(chat_client.EmptyCompletionError, match="thinking"):
        _client(retries=5).complete("hello")

    assert sleeps == []


def test_complete_raw_returns_the_choice_and_accepts_overrides(monkeypatch):
    seen: dict = {}

    def fake_urlopen(request, timeout=None):
        seen["body"] = json.loads(request.data.decode("utf-8"))
        payload = _reply("watermarked text")
        payload["choices"][0]["token_ids"] = [11, 12]
        return _FakeResponse(payload)

    monkeypatch.setattr(chat_client.urllib.request, "urlopen", fake_urlopen)

    choice = _client(extra_body={"top_p": 0.9}).complete_raw(
        "hello", seed=3, overrides={"watermarking": False}
    )

    assert choice["token_ids"] == [11, 12]
    assert seen["body"]["watermarking"] is False
    assert seen["body"]["top_p"] == 0.9
    assert seen["body"]["seed"] == 3


def test_overrides_cannot_replace_model_or_messages(monkeypatch):
    def fake_urlopen(request, timeout=None):
        return _FakeResponse(_reply("unused"))

    monkeypatch.setattr(chat_client.urllib.request, "urlopen", fake_urlopen)

    with pytest.raises(ValueError, match="overrides"):
        _client().complete_raw("hello", overrides={"model": "other-model"})


def test_send_seed_false_omits_the_field(monkeypatch):
    seen: dict = {}

    def fake_urlopen(request, timeout=None):
        seen["body"] = json.loads(request.data.decode("utf-8"))
        return _FakeResponse(_reply("ok"))

    monkeypatch.setattr(chat_client.urllib.request, "urlopen", fake_urlopen)

    _client(send_seed=False).complete("hello", seed=7)

    assert "seed" not in seen["body"]


def test_max_tokens_caps_a_runaway_rewrite(monkeypatch):
    seen: dict = {}

    def fake_urlopen(request, timeout=None):
        seen["body"] = json.loads(request.data.decode("utf-8"))
        return _FakeResponse(_reply("ok"))

    monkeypatch.setattr(chat_client.urllib.request, "urlopen", fake_urlopen)

    _client(max_tokens=4096).complete("hello")
    assert seen["body"]["max_tokens"] == 4096

    _client().complete("hello")
    assert "max_tokens" not in seen["body"]


def test_per_call_max_tokens_beats_the_client_default(monkeypatch):
    seen: dict = {}

    def fake_urlopen(request, timeout=None):
        seen["body"] = json.loads(request.data.decode("utf-8"))
        return _FakeResponse(_reply("ok"))

    monkeypatch.setattr(chat_client.urllib.request, "urlopen", fake_urlopen)

    _client(max_tokens=4096).complete("hello", max_tokens=640)
    assert seen["body"]["max_tokens"] == 640
