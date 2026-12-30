# Security Policy

## Reporting a vulnerability

Please don't open a public issue for security problems.

Report privately through GitHub: the Security tab, then "Report a vulnerability", or email <CONTACT EMAIL>.

Include what you found, how to reproduce it, and the impact. You'll get a reply within 7 days. Please give us a reasonable time to fix it before disclosing publicly.

## Scope

In scope: this repository's code, prompts, Docker, CI/CD and Terraform.

Especially interesting for this project:

- Ways to make the app answer without a relevant source (guardrail bypass, prompt injection through policy docs or questions)
- Ways for the agent to write to memory without human approval
- Leaking API keys, secrets or data through logs, errors or the MCP server

## Known limitations (not vulnerabilities)

These are documented gaps, listed in [docs/architecture.md](docs/architecture.md#security):

- No login. Anyone who can reach the app can use it and approve ticket answers. Run it only on a trusted network, or put it behind your own authentication.
- No HTTPS in the default nginx config.
- Logs contain the questions and answers in plain text.

## Supported versions

Only the latest release on `main` gets fixes.
