# Make It Yours in 5 Steps

Use this repo as a template for your own company. Everything below is configuration; no code changes needed.

> Keep your fork private if it contains real policies. Never commit real policies, questionnaires or API keys to a public repo.

## 1. Add your policy documents

Put your policies as Markdown files in a folder, one topic per `## ` heading. Each heading becomes one citable section.

```markdown
# Encryption Policy

## Encryption at Rest
All customer data is encrypted at rest using AES-256.

## Key Management
Keys are stored in a cloud KMS and rotated every 12 months.
```

Either replace the samples in `app/data_engineering/policies/`, or point to your own folder:

```bash
export POLICY_DIR=/path/to/your/policies
```

Tip: short, specific sections give better answers and clearer citations than long pages.

## 2. Set your company name and teams

```bash
export COMPANY_NAME="Your Company"                      # used in the prompts
export TICKET_TEAMS="security,legal,privacy,it"         # teams the agent can route tickets to (first one is the default)
```

## 3. Pick a model

Local and private (default) with [Ollama](https://ollama.com):

```bash
ollama pull llama3.2
export CHAT_MODEL=llama3.2
```

Hosted, any OpenAI-compatible API (OpenAI, Azure OpenAI, vLLM, LM Studio...):

```bash
export LLM_PROVIDER=openai
export OPENAI_BASE_URL=https://api.openai.com/v1          # Azure OpenAI: https://<resource>.openai.azure.com/openai/v1
export OPENAI_API_KEY=...                                 # never commit this; use your secret manager in production
export CHAT_MODEL=gpt-4o-mini                             # Azure OpenAI: your deployment name
```

With a hosted provider, questions and policy excerpts are sent to that provider. Check that this is acceptable for your data.

Some newer reasoning models reject `temperature` or JSON mode; pick a model that supports both, or adjust `_openai_chat` in `app/ai_engineering/llm.py`.

## 4. Check quality on your own questions

Make a labeled questionnaire like [`app/data_engineering/questionnaires/sample.csv`](../app/data_engineering/questionnaires/sample.csv): a `question` column, and an `expected_source` column with the policy section that should answer it (`file.md > Heading`), or empty if your policies don't cover it.

```bash
.venv/bin/python tools/eval.py --file my_questions.csv              # search only
.venv/bin/python tools/eval.py --file my_questions.csv --llm        # full pipeline
```

The gate fails if accuracy is below 90% or if any uncovered question gets an answer. If search misses, tune `MIN_SCORE` or improve your section headings. If the model misses, try another model or edit the prompts (next section).

## 5. Run and deploy

```bash
.venv/bin/uvicorn backend.main:app --app-dir app                  # local
```

Upload `.csv` or `.xlsx` questionnaires. The file needs a column with the header `question` (title rows above the header are fine).

To deploy: Docker with zero-downtime updates in [`infra/containers/`](../infra/containers/), or a cloud VM with [`infra/cloud/`](../infra/cloud/).

Before exposing it to a network: there's no login yet. Put it behind your company's authentication (VPN, SSO proxy). See [`SECURITY.md`](../SECURITY.md).

---

## Optional: edit the prompts

Prompts are plain text in [`app/prompts/`](../app/prompts/):

| File | Used for | Placeholders |
|---|---|---|
| `answer.txt` | Main answer step | `{company}`, `{excerpts}`, `{question}` |
| `agent.txt` | Review agent | `{teams}`, `{question}`, `{history}`, `{last_step}` |

Keep the placeholders and the JSON reply format. Other braces (like JSON examples) are left as they are. To keep your own prompts outside the repo: `export PROMPTS_DIR=/path/to/prompts`.

Always re-run `tools/eval.py --llm` after editing a prompt.

## All settings

| Variable | Default | What it does |
|---|---|---|
| `COMPANY_NAME` | `our company` | Company name in the prompts |
| `POLICY_DIR` | `app/data_engineering/policies` | Folder of policy `.md` files |
| `PROMPTS_DIR` | `app/prompts` | Folder of prompt `.txt` files |
| `TICKET_TEAMS` | `security,legal,compliance,it` | Teams the agent can route to |
| `LLM_PROVIDER` | `ollama` | `ollama` or `openai` (any OpenAI-compatible API) |
| `CHAT_MODEL` | `llama3.2` | Model (or Azure deployment) that writes answers |
| `OLLAMA_URL` | `http://localhost:11434` | Ollama address |
| `OPENAI_BASE_URL` | `https://api.openai.com/v1` | OpenAI-compatible API address |
| `OPENAI_API_KEY` | (empty) | API key for the hosted provider |
| `RETRIEVER` | `keyword` | `keyword` (BM25) or `embedding` (needs `EMBED_MODEL`) |
| `EMBED_MODEL` | `nomic-embed-text` | Embedding model, only for `RETRIEVER=embedding` |
| `MIN_SCORE` | 4.5 (keyword) / 0.55 (embedding) | How close a policy section must match |
| `TOP_K`, `NUM_PREDICT`, `KEEP_ALIVE`, `LLM_CACHE_SIZE`, `WORKERS` | see [evaluation.md](evaluation.md#inference-settings) | Inference settings |
| `AGENT_MAX_STEPS`, `AGENT_MEMORY_MATCH` | 4, 0.6 | Review agent limits |
| `LOG_DIR`, `AGENT_DATA_DIR` | `.runtime/logs`, `.runtime/agent_data` | Where runtime data is stored |
