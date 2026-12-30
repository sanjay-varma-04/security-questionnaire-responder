# Contributing

Thanks for helping! Bug reports, docs fixes and new features are all welcome.

## Set up

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
ollama pull llama3.2          # only needed to run the app or the LLM evals
```

See [`docs/run_locally.md`](docs/run_locally.md) for the full guide.

## Before you open a pull request

```bash
.venv/bin/ruff check .                               # lint
.venv/bin/python -m pytest -q                        # unit tests (no LLM needed)
.venv/bin/python tools/eval.py --min-accuracy 1.0    # search quality gate
```

CI runs the same checks, plus a Docker build and `terraform validate`.

If your change touches prompts, search or the agent, also run the full pipeline and include the result in the PR:

```bash
CHAT_MODEL=llama3.2 .venv/bin/python tools/eval.py --llm
```

## Rules of the project

1. No citation, no answer. Changes must never let the app answer without a relevant source. If you change guardrails, add a test that proves they still hold.
2. Measure, don't guess. Claims in docs (accuracy, speed) must come from a real run, with the model named.
3. No real company data. Never commit real policies, questionnaires, customer names, secrets or keys. Sample data stays fictional.
4. Keep it simple. Prefer small, readable changes and the existing folder layout (see the README).

## Where things go

| Change | Folder |
|---|---|
| UI | `app/frontend/` |
| API | `app/backend/` |
| Reading files, policy docs | `app/data_engineering/` |
| Search, prompts logic, LLM client | `app/ai_engineering/` |
| Prompt wording | `app/prompts/` |
| Review agent, MCP | `app/ai_agents/` |
| Logs and metrics | `app/observability/` |
| Docker, deploy, cloud | `infra/` |
| Evals, benchmarks | `tools/` |

## Commit and PR style

- One topic per PR, with a clear description of why.
- Add or update tests and docs in the same PR.
- Add a line to [`CHANGELOG.md`](CHANGELOG.md) under "Unreleased".

By contributing, you agree that your contributions are licensed under the [MIT License](LICENSE) and that you'll follow the [Code of Conduct](CODE_OF_CONDUCT.md).
