import json

import httpx
import pytest

from ai_engineering import llm


def use_fake_server(monkeypatch, provider: str, base_url: str, handler, headers=None):
    seen = []

    def record(request: httpx.Request):
        seen.append(request)
        return handler(request)

    monkeypatch.setattr(llm, "LLM_PROVIDER", provider)
    monkeypatch.setattr(llm, "CACHE_SIZE", 0)
    monkeypatch.setattr(llm, "_client", httpx.Client(base_url=base_url, headers=headers or {},
                                                     transport=httpx.MockTransport(record)))
    return seen


def test_openai_compatible_chat(monkeypatch):
    reply = {"choices": [{"message": {"content": '{"answered": true}'}}],
             "usage": {"prompt_tokens": 12, "completion_tokens": 3}}
    seen = use_fake_server(monkeypatch, "openai", "https://example.test/v1",
                           lambda r: httpx.Response(200, json=reply), {"Authorization": "Bearer k", "api-key": "k"})
    stats = {}
    assert llm.chat_json("Return JSON", stats) == {"answered": True}
    assert seen[0].url.path == "/v1/chat/completions"
    body = json.loads(seen[0].content)
    assert body["response_format"] == {"type": "json_object"} and body["temperature"] == 0
    assert stats["prompt_tokens"] == 12 and stats["output_tokens"] == 3


def test_openai_compatible_embeddings_keep_input_order(monkeypatch):
    data = {"data": [{"index": 1, "embedding": [0.0, 1.0]}, {"index": 0, "embedding": [1.0, 0.0]}]}
    use_fake_server(monkeypatch, "openai", "https://example.test/v1", lambda r: httpx.Response(200, json=data))
    assert llm.embed(["a", "b"]) == [[1.0, 0.0], [0.0, 1.0]]


def test_ollama_chat(monkeypatch):
    reply = {"message": {"content": '{"answered": false}'}, "prompt_eval_count": 5, "eval_count": 2}
    seen = use_fake_server(monkeypatch, "ollama", "http://ollama.test", lambda r: httpx.Response(200, json=reply))
    assert llm.chat_json("Return JSON") == {"answered": False}
    assert seen[0].url.path == "/api/chat" and json.loads(seen[0].content)["format"] == "json"


def test_bad_json_from_model_becomes_empty_dict(monkeypatch):
    reply = {"choices": [{"message": {"content": "Sure! Here you go"}}]}
    use_fake_server(monkeypatch, "openai", "https://example.test/v1", lambda r: httpx.Response(200, json=reply))
    assert llm.chat_json("Return JSON") == {}


def test_ollama_health_check_reports_missing_model(monkeypatch):
    use_fake_server(monkeypatch, "ollama", "http://ollama.test",
                    lambda r: httpx.Response(200, json={"models": [{"name": "other:latest"}]}))
    monkeypatch.setattr(llm, "CHAT_MODEL", "llama3.2")
    with pytest.raises(RuntimeError, match="ollama pull llama3.2"):
        llm.check_model()
