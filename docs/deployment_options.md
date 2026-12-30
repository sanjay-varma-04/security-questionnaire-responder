# Deployment Options on AWS, Azure and Google Cloud

![Deployment options](images/deployment-options.png)

The app needs three things: the FastAPI app, an Ollama model (about 8 GB of RAM, a GPU helps), and shared files in `.runtime/` (logs, agent memory, tickets). That decides which services fit.

| # | Way to deploy | AWS | Azure | Google Cloud | Fit |
|---|---|---|---|---|---|
| 1 | Virtual machine | Amazon EC2 | Azure Virtual Machines | Compute Engine | Good fit. This is what `infra/cloud/` builds today |
| 2 | Managed Kubernetes | Amazon EKS | Azure Kubernetes Service (AKS) | Google Kubernetes Engine (GKE) | Good at scale. GPU node pool for Ollama, shared storage for `.runtime/` |
| 3 | Managed containers | Amazon ECS (on EC2 for GPU) | Azure Container Apps | Cloud Run (with GPU) | Possible. App and Ollama as separate services |
| 4 | App hosting (PaaS) | AWS App Runner, Elastic Beanstalk | Azure App Service | App Engine (flexible) | App only. The model has to run somewhere else |
| 5 | Single container | Amazon Lightsail containers | Azure Container Instances | Cloud Run (CPU only) | App only. Fine for quick demos |
| 6 | Serverless functions | AWS Lambda | Azure Functions | Cloud Run functions | Poor fit. Requests take minutes, no GPU, no local files |
| 7 | Hosted LLM instead of Ollama | Amazon Bedrock | Azure OpenAI | Vertex AI | Changes the design. Questions and policy text go to the cloud's model service |

7 ways on 3 clouds gives 21 service options.

## What this repo supports today

- Option 1 on all three clouds, with Terraform in [`infra/cloud/`](../infra/cloud/). Validated with `terraform validate`, not yet applied to a real account.
- Option 7 with Azure OpenAI, through `LLM_PROVIDER=openai` (see [customize.md](customize.md)). Tested against a mock server only. Bedrock and Vertex AI would need an OpenAI-compatible gateway or a small change in `app/ai_engineering/llm.py`.

## What would make options 2 to 5 easier

1. Move `.runtime/` data into a database (for example Postgres), so several app copies can share it without a shared disk.
2. Add Kubernetes manifests (Deployment, Service, a GPU node pool for Ollama). The same manifests would run on EKS, AKS and GKE.
