"""LLM client. Two providers:

- ollama (default): local models, nothing leaves the machine
- openai: any OpenAI-compatible API (OpenAI, Azure OpenAI v1 endpoint, vLLM, LM Studio, ...)
"""
import json
import os

import httpx

LLM_PROVIDER = os.getenv("LLM_PROVIDER", "ollama")
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
CHAT_MODEL = os.getenv("CHAT_MODEL", "llama3.2")
EMBED_MODEL = os.getenv("EMBED_MODEL", "nomic-embed-text")

# Inference settings (see tools/benchmark.py and docs/evaluation.md for their measured effect)
NUM_PREDICT = int(os.getenv("NUM_PREDICT") or 0)        # cap on output tokens; 0 = no cap
KEEP_ALIVE = os.getenv("KEEP_ALIVE", "30m")             # Ollama: keep the model loaded between requests
CACHE_SIZE = int(os.getenv("LLM_CACHE_SIZE", "512"))    # identical prompts reuse the answer; 0 = off

if LLM_PROVIDER == "openai":
    # "api-key" is what Azure OpenAI expects; other providers use the Bearer token
    _headers = {"Authorization": f"Bearer {OPENAI_API_KEY}", "api-key": OPENAI_API_KEY} if OPENAI_API_KEY else {}
    _client = httpx.Client(base_url=OPENAI_BASE_URL, headers=_headers, timeout=300)
else:
    _client = httpx.Client(base_url=OLLAMA_URL, timeout=300)
_cache: dict[str, dict] = {}


def check_model() -> None:
    """Raise if the LLM is unreachable or (for Ollama) the chat model isn't downloaded."""
    if LLM_PROVIDER == "openai":
        _client.get("/models", timeout=5).raise_for_status()
        return
    r = _client.get("/api/tags", timeout=5)
    r.raise_for_status()
    names = {m["name"] for m in r.json()["models"]} | {m["name"].split(":")[0] for m in r.json()["models"]}
    if CHAT_MODEL not in names:
        raise RuntimeError(f"Model '{CHAT_MODEL}' not found in Ollama. Run: ollama pull {CHAT_MODEL}")


def embed(texts: list[str]) -> list[list[float]]:
    if LLM_PROVIDER == "openai":
        r = _client.post("/embeddings", json={"model": EMBED_MODEL, "input": texts})
        r.raise_for_status()
        return [d["embedding"] for d in sorted(r.json()["data"], key=lambda d: d["index"])]
    r = _client.post("/api/embed", json={"model": EMBED_MODEL, "input": texts})
    r.raise_for_status()
    return r.json()["embeddings"]


def chat_json(prompt: str, stats: dict | None = None) -> dict:
    """Ask the model for JSON. If `stats` is given, it's filled with token counts and timings."""
    key = f"{LLM_PROVIDER}\n{CHAT_MODEL}\n{NUM_PREDICT}\n{prompt}"
    if CACHE_SIZE and key in _cache:
        if stats is not None:
            stats.update(cached=True)
        return _cache[key]

    content, call_stats = (_openai_chat if LLM_PROVIDER == "openai" else _ollama_chat)(prompt)
    if stats is not None:
        stats.update(cached=False, **call_stats)
    try:
        out = json.loads(content)
    except json.JSONDecodeError:
        out = {}

    if CACHE_SIZE:
        if len(_cache) >= CACHE_SIZE:
            _cache.pop(next(iter(_cache)))
        _cache[key] = out
    return out


def _ollama_chat(prompt: str) -> tuple[str, dict]:
    r = _client.post("/api/chat", json={
        "model": CHAT_MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "format": "json",
        "stream": False,
        "keep_alive": KEEP_ALIVE,
        "options": {"temperature": 0, **({"num_predict": NUM_PREDICT} if NUM_PREDICT else {})},
    })
    r.raise_for_status()
    body = r.json()
    return body["message"]["content"], {
        "prompt_tokens": body.get("prompt_eval_count", 0), "output_tokens": body.get("eval_count", 0),
        "load_seconds": round(body.get("load_duration", 0) / 1e9, 3),
        "generate_seconds": round(body.get("eval_duration", 0) / 1e9, 3)}


def _openai_chat(prompt: str) -> tuple[str, dict]:
    r = _client.post("/chat/completions", json={
        "model": CHAT_MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0,
        "response_format": {"type": "json_object"},
        **({"max_tokens": NUM_PREDICT} if NUM_PREDICT else {}),
    })
    r.raise_for_status()
    body = r.json()
    usage = body.get("usage") or {}
    return body["choices"][0]["message"]["content"] or "", {
        "prompt_tokens": usage.get("prompt_tokens", 0), "output_tokens": usage.get("completion_tokens", 0)}


def unload_model() -> None:
    """Free the model from memory (used to measure cold starts). Only applies to Ollama."""
    if LLM_PROVIDER == "ollama":
        _client.post("/api/generate", json={"model": CHAT_MODEL, "keep_alive": 0}).raise_for_status()
