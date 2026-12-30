# Cloud Platforms (Terraform)

Same setup on each cloud: one Ubuntu VM (~8 GB RAM), ports 22 and 80 open only to the IPs you list, and [`cloud-init.sh.tftpl`](cloud-init.sh.tftpl) on first boot (installs Docker, clones the repo, starts Ollama, downloads the model, first deploy).

| Cloud | Folder | Main resources |
|---|---|---|
| AWS | [`aws/`](aws/) | EC2, security group, key pair (IMDSv2, encrypted disk) |
| Azure | [`azure/`](azure/) | Resource group, VNet, NSG, public IP, Linux VM |
| GCP | [`gcp/`](gcp/) | Compute instance, firewall rule (shielded VM) |

## Deploy

```bash
cd infra/cloud/aws                                   # or infra/cloud/azure, infra/cloud/gcp
cp terraform.tfvars.example terraform.tfvars   # your repo URL + your IP
terraform init
terraform apply                                # prints the app URL and SSH command
terraform destroy                              # when done, so you stop paying
```

The repo must be public (or change the `git clone` in `cloud-init.sh.tftpl`). First boot takes a few minutes while the model downloads.

Status: `terraform validate` passes for all three. Not yet applied to a real account.

## Debugging on the server

```bash
ssh ubuntu@<vm-ip>                                 # azureuser@<vm-ip> on Azure
sudo cat /var/log/cloud-init-output.log            # did the first boot work?
cd /opt/sqr && export COMPOSE_FILE=infra/containers/docker-compose.yml
docker compose ps                                  # running and healthy containers
docker compose logs -f app-blue                    # app logs
tail -f .runtime/logs/answers.jsonl                # every answer, live
df -h && free -h                                   # disk and memory (models are large)
```

Other ways to deploy (Kubernetes, managed containers, PaaS, hosted models) and the service names on each cloud: [docs/deployment_options.md](../../docs/deployment_options.md).
