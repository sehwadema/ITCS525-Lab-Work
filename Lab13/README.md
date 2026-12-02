# Lecture 13: Infrastructure as Code with Terraform (Starter)

Starter code for [ITCS525 Lecture 13: Infrastructure as Code with Terraform](https://app.notion.com/p/41ddd5f44b7f811691e5e2600497317c).
Everything runs on your own computer with Docker. No cloud account is needed.

```text
lecture-13/
├── tf-practice/          Activities 1–4: you create the .tf files here
├── app/main.py           FastAPI app from Lecture 9 (/ and /test-db)
├── Dockerfile
├── requirements.txt
├── .dockerignore         already excludes infra/
└── infra/                Activities 5–7
    ├── main.tf           network, volume, and MySQL image done; 3 TODOs
    ├── variables.tf      done
    ├── outputs.tf        done
    ├── terraform.tfvars.example
    └── .gitignore
```

## 1. Install and check

Install Terraform **or** OpenTofu (see the lecture page), start Docker Desktop, then:

```bash
terraform -version        # with OpenTofu: tofu -version
docker info
```

Both commands must print version information without errors.

## 2. Activities 1–4

```bash
cd tf-practice
```

Follow the lecture page: create `main.tf`, then run `terraform init`,
`terraform plan`, and `terraform apply`. Nginx appears at http://localhost:8080.
Finish Activity 4 with `terraform destroy`.

## 3. Activities 5–7

Complete the three TODOs in `infra/main.tf`, then:

```bash
cd infra
cp terraform.tfvars.example terraform.tfvars
terraform init
terraform fmt
terraform validate
terraform plan            # expect: Plan: 6 to add, 0 to change, 0 to destroy.
terraform apply
```

The first `apply` builds the backend image and waits for MySQL to become healthy.
This can take a minute or two. Then:

```bash
curl http://localhost:34250/
curl http://localhost:34250/test-db       # expect: {"db_result":1}
```

If port 34250 is in use, run `terraform apply -var="backend_port=34251"` and use
that port instead.

When you finish, run `terraform destroy`. **This also deletes the database volume
and its data.**

## Troubleshooting

| Problem | Fix |
| --- | --- |
| `Cannot connect to the Docker daemon` | Start Docker Desktop. Still failing? Run `docker context inspect --format '{{.Endpoints.docker.Host}}'` and add `host = "<that value>"` inside `provider "docker" {}`. On Windows, use `host = "npipe:////.//pipe//docker_engine"`. |
| `port is already allocated` | Stop the other container (for example, `docker compose down` in your Lecture 9 project) or change the port. |
| `container name ... is already in use` | Remove it with `docker rm -f NAME`, then apply again. |
| Apply times out waiting for the database | Check `docker logs iac-database`. The first start is slow. |

Never commit `terraform.tfstate` or `terraform.tfvars`: they contain passwords.
The `.gitignore` files already exclude them.
