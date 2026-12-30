PY         := .venv/bin/python
CHAT_MODEL ?= llama3.2
PORT       ?= 8000
VERSION    ?= $(shell date +%Y%m%d%H%M)

.PHONY: help setup run lint test eval eval-llm check benchmark mcp deploy clean

help:      ## Show all commands
	@grep -E '^[a-z-]+:.*##' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  make %-10s %s\n", $$1, $$2}'

setup:     ## Create .venv and install dependencies
	python3 -m venv .venv
	$(PY) -m pip install -q -r requirements-dev.txt

run:       ## Start the app on http://localhost:8000 (CHAT_MODEL=granite to change model)
	CHAT_MODEL=$(CHAT_MODEL) .venv/bin/uvicorn backend.main:app --app-dir app --port $(PORT)

lint:      ## Lint with ruff
	.venv/bin/ruff check .

test:      ## Unit tests
	$(PY) -m pytest -q

eval:      ## AI quality gate: search only, no LLM needed
	$(PY) tools/eval.py --min-accuracy 1.0

eval-llm:  ## AI quality gate: full pipeline with the LLM
	CHAT_MODEL=$(CHAT_MODEL) $(PY) tools/eval.py --llm

check: lint test eval  ## Everything CI runs (without Docker/Terraform)

benchmark: ## Inference optimization benchmark (MODELS=granite,llama3.2 to compare models)
	CHAT_MODEL=$(CHAT_MODEL) $(PY) tools/benchmark.py $(if $(MODELS),--models $(MODELS))

mcp:       ## Start the MCP server (stdio) for MCP clients
	$(PY) app/ai_agents/mcp_server.py

deploy:    ## Zero-downtime Docker deploy (VERSION=2.0 to set a version)
	./infra/devops/deploy.sh $(VERSION)

clean:     ## Remove caches
	rm -rf .pytest_cache */__pycache__ */*/__pycache__
