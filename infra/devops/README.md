# DevOps

## Zero-downtime deploy: [`deploy.sh`](deploy.sh)

```bash
./infra/devops/deploy.sh 2.0
```

```mermaid
flowchart TB
    D[deploy.sh] -->|1. build + start| G[idle color, e.g. app-green]
    D -->|2. wait for /health| G
    D -->|3. point nginx to green + reload| N[nginx]
    D -->|4. stop old| B[app-blue]
```

1. Build the new version into the idle color. The live one keeps serving users.
2. Wait for `/health` (index loaded + model available). If it never passes: abort, users stay on the old version.
3. Switch nginx and reload. Open connections aren't dropped.
4. Stop the old color. Next deploy, the colors swap.

The first run starts `app-blue` and nginx.

## CI/CD: [`/.github/workflows/ci-cd.yml`](../../.github/workflows/ci-cd.yml)

GitHub only reads workflows from `.github/workflows/`, so the file lives there.

```mermaid
flowchart LR
    PR[Push / PR] --> T[Unit tests]
    PR --> E[AI quality gate]
    PR --> D[Docker build]
    PR --> TF[Terraform validate x3 clouds]
    T & E & D & TF -->|main only| DEP[SSH: git pull + deploy.sh]
    DEP --> S[Smoke test /health]
```

To turn on CD, add in the GitHub repo settings: variable `DEPLOY_HOST` (VM IP), optional variable `DEPLOY_USER` (`ubuntu` on AWS/GCP, `azureuser` on Azure), secret `DEPLOY_SSH_KEY`.

Status: the pipeline hasn't run yet (the repo isn't on GitHub). The deploy script hasn't run end to end, because the Docker images couldn't be downloaded on the network it was built on.
