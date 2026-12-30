# Changelog

All notable changes are listed here. Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Versions follow [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.1.0]

First public version.

### Added

- Answer security questionnaires (`.csv` or `.xlsx`) from policy docs, with a citation for every answer; questions the docs don't cover are flagged instead of guessed
- BM25 keyword search (default) or embeddings
- Review agent with tools, memory of human-approved answers, and tickets routed to teams
- MCP server exposing the tools to other agents
- LLM providers: Ollama (local) or any OpenAI-compatible API (OpenAI, Azure OpenAI, vLLM, LM Studio)
- Editable prompts in `app/prompts/`; settings for company name, ticket teams, policy folder
- AI Ops: answer logs, `/stats`, Prometheus `/metrics`
- Eval quality gate and inference optimization benchmark (`tools/`)
- Docker Compose with zero-downtime blue/green deploys
- Terraform for AWS, Azure and GCP
- GitHub Actions CI/CD: lint, tests, quality gate, Docker build, Terraform validate, deploy
