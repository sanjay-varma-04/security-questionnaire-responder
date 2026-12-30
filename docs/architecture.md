# Architecture

![Architecture overview](images/architecture-overview.png)

## Components

| Component | Code | What it does |
|---|---|---|
| Web UI | [app/frontend](../app/frontend/) | Upload a questionnaire, see answers and sources, approve tickets |
| API | [app/backend](../app/backend/) | FastAPI: `/answer`, `/tickets`, `/memory`, `/health`, `/stats`, `/metrics` |
| Ingestion | [app/data_engineering](../app/data_engineering/) | Splits policy docs into sections; reads `.csv` and `.xlsx` questionnaires |
| Search and answers | [app/ai_engineering](../app/ai_engineering/) | BM25 search, the answer guardrails, the LLM client (Ollama or OpenAI-compatible) |
| Prompts | [app/prompts](../app/prompts/) | Plain-text prompts, editable without code changes |
| Review agent | [app/ai_agents](../app/ai_agents/) | Tools, memory of approved answers, tickets, MCP server |
| Observability | [app/observability](../app/observability/) | Logs every answer; serves `/stats` and Prometheus `/metrics` |
| Containers and deploy | [infra/containers](../infra/containers/), [infra/devops](../infra/devops/) | Docker, nginx, zero-downtime blue/green deploy |
| Cloud | [infra/cloud](../infra/cloud/) | Terraform for one VM on AWS, Azure or Google Cloud |
| Quality and speed | [tools](../tools/) | `eval.py` (quality gate, runs in CI), `benchmark.py` (inference settings) |

## How one question is answered

![Question flow](images/architecture.png)

1. Search finds the 3 policy sections that match best. If the best match scores below `MIN_SCORE`, the question is flagged without calling the LLM.
2. The LLM gets only those sections and must name the one it used.
3. If it can't name a real section, the answer is thrown away and the question is flagged.
4. Optionally, flagged questions go to the review agent. It can only answer with a source that is relevant to the original question. Otherwise it opens a ticket.
5. When a person approves a ticket answer, it's saved to memory and reused next time.

## Design decisions

| Decision | Why | Trade-off |
|---|---|---|
| Local LLM (Ollama) by default | Customer data never leaves the machine | Smaller models, slower than hosted APIs |
| BM25 keyword search | No extra model; found the right policy for 25 of 25 sample questions | Misses synonyms; `RETRIEVER=embedding` is available |
| "No source, no answer", checked in code | A wrong security answer is worse than "needs review" | Some answerable questions go to a person |
| Agent memory learns only from people | The agent can't teach itself wrong answers | Needs a reviewer in the loop |
| Blue/green behind nginx | Zero-downtime deploys, instant rollback | Twice the memory during a deploy |
| Files in `.runtime/` instead of a database | Simple to run and inspect | One server only; a database is needed to scale out |

## Integrations

| Built | Not built yet |
|---|---|
| CSV and Excel in, CSV out | Writing answers back into the original Excel file |
| Ollama or any OpenAI-compatible API (OpenAI, Azure OpenAI, vLLM, LM Studio) | Policy docs from Confluence, SharePoint or Google Drive |
| MCP server, so other agents can use the tools | Jira or ServiceNow tickets (today: a local ticket file) |
| Prometheus-format `/metrics` | |

## Security

In place:

- Local model by default, so questions and policies stay on the machine. With `LLM_PROVIDER=openai`, they go to that provider.
- Answers only from approved docs, with a source; uncertain answers go to a person.
- Agent guardrails: cited sources must be relevant; memory only from approved answers.
- Every answer is logged with its source.
- Cloud VMs open SSH and HTTP only to listed IPs, with encrypted disks.
- Secrets stay out of git (`.env`, `terraform.tfvars`, Terraform state).

Not built yet: login, HTTPS, role-based access, and removing sensitive data from logs. Until there's a login, run it only on a trusted network. To report a vulnerability, see [SECURITY.md](../SECURITY.md).

## Limits

Questions are answered about 2 to 4 seconds each on a laptop, one server at a time. For many concurrent users, the next steps are a job queue, more model replicas, and a shared database instead of `.runtime/` files.
