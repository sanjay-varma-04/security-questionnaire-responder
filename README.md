# Security Questionnaire Responder

Before a company buys software, its security team usually sends the vendor a questionnaire with 100 to 300 questions. Someone on the vendor side then spends days copying answers out of policy documents.

This project answers those questionnaires from your own policy docs. You upload a `.csv` or `.xlsx` file, and every answer comes with a citation to the policy section it came from. If the docs don't cover a question, it isn't guessed. A review agent tries again with its tools and memory, and if that fails, the question becomes a ticket for the right team.

It runs on a local model through Ollama by default, so nothing leaves your machine. Any OpenAI-compatible API works too.

![Architecture](docs/images/architecture-overview.png)

## Results

On a 25-question sample with a local 7B model (granite):

- 18 of 18 covered questions answered with the right source (14 by the main step, 4 by the review agent)
- 7 of 7 uncovered questions turned into tickets
- 0 made-up answers

## Quick start

```bash
ollama serve &
ollama pull llama3.2
python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
CHAT_MODEL=llama3.2 .venv/bin/uvicorn backend.main:app --app-dir app
```

Then open http://localhost:8000 and upload `app/data_engineering/questionnaires/sample.csv`.

## Where to start

| You are | Read |
|---|---|
| New to the project | [docs/run_locally.md](docs/run_locally.md): run it and click through, with screenshots |
| Developer | [CONTRIBUTING.md](CONTRIBUTING.md) and the folder READMEs in `app/` and `infra/` |
| Architect | [docs/architecture.md](docs/architecture.md) and [docs/deployment_options.md](docs/deployment_options.md) |
| Tech lead or manager | [docs/case_study.md](docs/case_study.md) and [docs/evaluation.md](docs/evaluation.md) |
| Adopting it for your company | [docs/customize.md](docs/customize.md) |

## Layout

```
app/                  the application
  frontend/           web page
  backend/            FastAPI
  data_engineering/   policy docs, file reading, sample questionnaire
  ai_engineering/     search, answer guardrails, LLM client
  ai_agents/          review agent, memory, tickets, MCP server
  prompts/            prompt text files
  observability/      answer logs and metrics
infra/
  containers/         Dockerfile, docker-compose, nginx
  devops/             blue/green deploy script
  cloud/              Terraform for AWS, Azure and Google Cloud
tools/                eval.py (quality gate) and benchmark.py (speed)
docs/                 guides, architecture, results
tests/                unit tests
```

Runtime data (logs, agent memory, tickets) goes into `.runtime/`, which isn't committed.

## Tests

```bash
.venv/bin/ruff check .
.venv/bin/python -m pytest -q
.venv/bin/python tools/eval.py --min-accuracy 1.0   # search only, no model needed
.venv/bin/python tools/eval.py --llm                # full pipeline
```

## Limitations

There's no login yet, so only run it on a trusted network or behind your own authentication. The Docker deploy, the CI/CD pipeline and the Terraform haven't been run end to end. The sample data is small and made up.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Please report security issues privately, as described in [SECURITY.md](SECURITY.md).

## License

[MIT](LICENSE). The policy documents in this repo are fictional. Don't commit real company or customer data.
