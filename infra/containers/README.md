# Containers

| File | What it does |
|---|---|
| [`Dockerfile`](Dockerfile) | App image (build from the repo root: `docker build -f infra/containers/Dockerfile .`) |
| [`docker-compose.yml`](docker-compose.yml) | `nginx` + `app-blue` + `app-green`, plus `ollama` on cloud servers (`COMPOSE_PROFILES=ollama`) |
| [`nginx/nginx.conf`](nginx/nginx.conf) | Reverse proxy; sends traffic to whichever color is in `nginx/active.conf` |
| [`.env.example`](.env.example) | All settings. Copy to `infra/containers/.env` |

## Run locally

```bash
cp infra/containers/.env.example infra/containers/.env
./infra/devops/deploy.sh 1.0     # first deploy: app-blue + nginx on http://localhost:8080
```

Ollama runs on your machine; the containers reach it at `host.docker.internal:11434`.

`nginx/active.conf` is written by the deploy script, so it's not in git.

Kubernetes: not built yet.
