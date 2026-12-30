# AI Engineering

| File | What it does |
|---|---|
| [`search.py`](search.py) | Retrieval (the "R" in RAG): BM25 keyword search by default, or embeddings |
| [`answer.py`](answer.py) | Guardrails around the answer step |
| [`prompts.py`](prompts.py) | Loads prompt text from [`app/prompts/`](../prompts/) and fills `{placeholders}` |
| [`llm.py`](llm.py) | LLM client (Ollama or OpenAI-compatible): chat, embeddings, health check, cache |

## Guardrails ("no citation, no answer")

1. If the best policy match scores below `MIN_SCORE`, flag NEEDS REVIEW without calling the LLM.
2. The LLM may only use the top 3 policy sections, and must say if they don't answer the question.
3. The answer must cite at least one of those sections (in `sources` or inline like `[S1]`). Otherwise, flag it.

## Settings

| Env var | Default | What it does |
|---|---|---|
| `LLM_PROVIDER` | `ollama` | `ollama` or `openai` (any OpenAI-compatible API) |
| `CHAT_MODEL` | `llama3.2` | Model (or Azure deployment) that writes answers |
| `COMPANY_NAME` | `our company` | Company name in the prompts |
| `RETRIEVER` | `keyword` | `keyword` (BM25) or `embedding` (needs `EMBED_MODEL`) |
| `EMBED_MODEL` | `nomic-embed-text` | Only used when `RETRIEVER=embedding` |
| `MIN_SCORE` | 4.5 (keyword) / 0.55 (embedding) | Raise to flag more, lower to answer more |
| `OLLAMA_URL` | `http://localhost:11434` | Where Ollama runs |
| `OPENAI_BASE_URL`, `OPENAI_API_KEY` | OpenAI | For `LLM_PROVIDER=openai` |

All settings: [`docs/customize.md`](../../docs/customize.md#all-settings).

## What I learned

- A chat model used for embeddings matched only 12 of 18 covered questions to the right policy. BM25 matched all 18.
- Small models ignore output formats: citations came inline, or the answer was missing. Accepting inline citations and adding a full example to the prompt took answers from 8 to 14 of 18.
