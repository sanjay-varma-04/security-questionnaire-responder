# Run It Locally

Everything runs on your own machine. No cloud account and no API keys.

## What you need

| Tool | Why | Check |
|---|---|---|
| Python 3.11+ | Runs the app | `python3 --version` |
| [Ollama](https://ollama.com) | Runs the LLM locally | `ollama --version` |
| A chat model in Ollama | Writes the answers | `ollama list` |
| Docker or Podman (optional) | Only for the blue/green deploy demo | `docker --version` |
| Terraform (optional) | Only for cloud deploys | `terraform --version` |

## 1. Start Ollama and get a model (one time)

```bash
ollama serve            # leave this running in its own terminal
ollama pull llama3.2    # ~2 GB. Any chat model works (llama3.2, granite, qwen2.5, mistral...)
ollama list             # note the model name
```

Can't download models on your network? If you already have a model inside a Podman/Docker volume (for example from running the `ollama/ollama` container before), copy it into your local Ollama instead of downloading:

```bash
podman run --rm -v <volume-name>:/data --entrypoint tar docker.io/ollama/ollama:latest -C /data -cf - models \
  | tar -C ~/.ollama -xf -
ollama list
```

## 2. Install the app (one time)

From the repo root:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
```

## 3. Run it

```bash
CHAT_MODEL=llama3.2 .venv/bin/uvicorn backend.main:app --app-dir app      # use the name from `ollama list`
```

Leave this terminal open, then:

1. Open http://localhost:8000
2. Click Choose File and pick `app/data_engineering/questionnaires/sample.csv`
3. Click Answer questionnaire (about a minute for 25 questions)
4. Click Download CSV to export
5. Check AI Ops: http://localhost:8000/stats and http://localhost:8000/metrics

![Results](images/results.png)

Green rows are answered, with the policy section under each answer. Yellow rows weren't guessed.

## 4. Try the review agent and its memory

1. Tick Send flagged questions to the review agent and upload the sample again (about 1 to 3 minutes).
   Flagged questions are either answered by the agent (with a relevant source) or become tickets routed to a team. Click Agent steps on any row to see what it did.

   ![Review agent](images/review-agent.png)

2. Scroll to Open tickets, write an answer for a ticket (for example SOC 2), and click Approve answer.

   ![Tickets](images/tickets.png)

3. Upload a CSV with the same question. The agent now answers it from memory, citing the approved ticket. Reworded questions may still become tickets with a small model.

   ![Memory](images/memory.png)

Agent data is stored in `.runtime/agent_data/` (delete the folder to start fresh).

## 5. Test it

```bash
.venv/bin/python -m pytest -q                                  # unit tests (agent, MCP, guardrails, metrics)
.venv/bin/python tools/eval.py --min-accuracy 1.0      # search quality gate (no LLM)
CHAT_MODEL=llama3.2 .venv/bin/python tools/eval.py --llm   # full pipeline quality gate
CHAT_MODEL=llama3.2 .venv/bin/python tools/benchmark.py        # inference optimization benchmark (~6 min)
```

## 6. Connect an MCP client (optional)

Start the MCP server with `.venv/bin/python app/ai_agents/mcp_server.py`, or add it to your MCP client config. See [`ai_agents/README.md`](../app/ai_agents/README.md#mcp-server).

## Shortcuts with `make` (optional)

| Command | Same as |
|---|---|
| `make setup` | Step 2 |
| `make run CHAT_MODEL=granite` | Step 3 |
| `make check` | Unit tests + search quality gate |
| `make eval-llm CHAT_MODEL=granite` | Full pipeline quality gate |
| `make benchmark CHAT_MODEL=granite` | Inference optimization benchmark |
| `make mcp` | Start the MCP server |
| `make deploy VERSION=2.0` | Docker blue/green deploy |
| `make help` | List all commands |

On macOS, `make` needs the Xcode command line tools license accepted once: `sudo xcodebuild -license accept`.

## Optional: Docker with zero-downtime deploys

Needs the `python:3.11-slim` and `nginx:1.27-alpine` images to be downloadable.

```bash
cp infra/containers/.env.example infra/containers/.env       # set CHAT_MODEL to your model
./infra/devops/deploy.sh 1.0                           # first deploy, on http://localhost:8080
./infra/devops/deploy.sh 2.0                           # zero-downtime switch from blue to green
```

The footer of the page shows which color and version served you.

## Settings

All optional, set as environment variables (or in `infra/containers/.env` for Docker):

| Variable | Default | What it does |
|---|---|---|
| `CHAT_MODEL` | `llama3.2` | Ollama model that writes answers |
| `OLLAMA_URL` | `http://localhost:11434` | Where Ollama runs |
| `RETRIEVER` | `keyword` | `keyword` (BM25) or `embedding` (needs `ollama pull nomic-embed-text`) |
| `MIN_SCORE` | 4.5 | How close a policy must match before the LLM is asked |
| `LOG_DIR` | `.runtime/logs` | Where `answers.jsonl` is written |
| `AGENT_DATA_DIR` | `.runtime/agent_data` | Agent memory and tickets |
| `AGENT_MAX_STEPS` | 4 | Tool calls the agent may make per question |
| `TOP_K`, `NUM_PREDICT`, `KEEP_ALIVE`, `LLM_CACHE_SIZE`, `WORKERS` | see [evaluation.md](evaluation.md#inference-settings) | Inference settings |

## Troubleshooting

| Problem | Fix |
|---|---|
| Browser: "localhost refused to connect" | The app isn't running. Start step 3 and keep that terminal open |
| `/health` says `Model '...' not found` | `CHAT_MODEL` doesn't match `ollama list`. Use the exact name |
| `/health` says connection refused | Ollama isn't running: `ollama serve` |
| `Address already in use` | Another app uses port 8000: add `--port 8001` |
| Every question is NEEDS REVIEW | Model too small or wrong name; try another model and run `eval.py --llm` |
| Very slow answers | Normal on CPU. A 3B model is ~2x faster than a 7B one |
| `make: You have not agreed to the Xcode license` | Use the plain commands above, or accept the license once |
