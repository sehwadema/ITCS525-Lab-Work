# Lab 13: Infrastructure as Code with Terraform

**Course:** ITCS525 – Software and Application Development  
**Name:** Tshewang Dema  
**Student ID:** 6938941
**Date:** 2 December 2026

## 1. Objective

The objective of this lab was to practise Infrastructure as Code (IaC) using Terraform and Docker. The activities covered resource creation, replacement, drift detection, scaling, application deployment, code updates and database persistence.

## 2. Development Environment

| Component | Details |
|---|---|
| Operating system | macOS (Apple Silicon) |
| Terraform | v1.17.2 |
| Docker Engine | v29.9.3 |
| Terraform Docker provider | kreuzwerker/docker v3.9.0 |
| Code editor | Visual Studio Code |
| Backend | FastAPI |
| Database | MySQL 8.4 |

## 3. Activity 1: Your First Terraform Resource

I created a Terraform configuration in the `tf-practice` directory to manage an Nginx image and container.

The container was configured to map host port 8080 to container port 80.

### Verification

The following commands were used:

```bash
terraform init
terraform fmt
terraform validate
terraform plan
terraform apply
docker ps
terraform state list
```

The initial deployment created two resources:

```text
Apply complete! Resources: 2 added, 0 changed, 0 destroyed.
```

The Terraform state contained:

```text
docker_container.web
docker_image.nginx
```

Running `terraform apply` again resulted in no changes.

### Observation

Terraform uses a declarative configuration to manage the desired state of infrastructure. Repeatedly applying an unchanged configuration does not create duplicate resources, demonstrating idempotency.

## 4. Activity 2: Change and Replace

I changed the external port of the Nginx container from 8080 to 8081 in `main.tf`.

```hcl
ports {
  internal = 80
  external = 8081
}
```

### Verification

Terraform identified that the port change required container replacement.

```text
Plan: 1 to add, 0 to change, 1 to destroy.
```

| Attribute | Before | After |
|---|---|---|
| Container ID | c09c8bf4cea6 | 8ba970f0414b |
| External port | 8080 | 8081 |
| Container name | iac-web | iac-web |

The Nginx image remained unchanged.

### Observation

Some resource attributes cannot be modified in place. Terraform replaces the affected resource when necessary to achieve the desired configuration.

## 5. Activity 3: Detect Drift

I manually removed the Nginx container outside Terraform using:

```bash
docker rm -f iac-web
```

I then ran:

```bash
terraform plan
terraform apply
```

### Verification

Terraform detected that the container was missing.

```text
Plan: 1 to add, 0 to change, 0 to destroy.
```

A new container was created with ID `d499dcfe22b4`, using the existing Nginx image and port 8081.

### Observation

Terraform detects differences between the actual infrastructure and the desired configuration. Applying the configuration reconciles these differences.

## 6. Activity 4: Variables, Outputs, and Scaling

I refactored the configuration by adding `variables.tf` and `outputs.tf` and modifying the container resource to use `count`.

The configuration used:

- `web_port` to define the starting host port.
- `web_count` to define the number of containers.
- `count.index` to generate unique container names and ports.
- `web_urls` to display the generated URLs.

### Refactoring

The existing container was replaced because its name changed to `iac-web-0` and its external port changed to 8080.

```text
Plan: 1 to add, 0 to change, 1 to destroy.
```

### Scaling up

```bash
terraform apply -var="web_count=3"
```

Three running containers were verified using `docker ps`.

| Container | Container ID | External port |
|---|---|---|
| iac-web-0 | fe0cb08753ed | 8080 |
| iac-web-1 | fedd084662a0 | 8081 |
| iac-web-2 | 861b7dd04b3a | 8082 |

### Scaling down

```bash
terraform apply -var="web_count=1"
```

Actual result:

```text
Apply complete! Resources: 0 added, 0 changed, 2 destroyed.
```

The original `iac-web-0` container retained its ID.

### Cleanup

```bash
terraform destroy
```

Actual result:

```text
Destroy complete! Resources: 2 destroyed.
```

No Nginx containers from the activity remained. The `nginx:stable` image was retained locally because `keep_locally` was set to `true`.

### Observation

Terraform variables allow infrastructure to be scaled without modifying the resource configuration. Existing resource instances are retained when they are still required.

## 7. Activity 5: Deploy the Stack

I used the provided Lecture 13 starter project to deploy a FastAPI and MySQL application stack.

The initial Terraform plan contained only three resources because the starter configuration included three incomplete TODO sections.

I completed the following resources using the lecture examples:

| TODO | Implementation |
|---|---|
| TODO 1 | MySQL database container |
| TODO 2 | Backend Docker image |
| TODO 3 | Backend container |

The completed configuration managed six resources.

| Resource | Name |
|---|---|
| Docker network | iac-net |
| Docker volume | iac-dbdata |
| MySQL image | mysql:8.4 |
| Backend image | iac-backend:dev |
| Database container | iac-database |
| Backend container | iac-backend |

The database container was configured with a persistent volume, network alias and healthcheck. The backend container used an explicit dependency on the database container.

I also configured `terraform.tfvars` with the classroom credentials and checked the `.gitignore` and `.dockerignore` files.

### Deployment

```bash
terraform fmt
terraform validate
terraform plan
terraform apply
```

Actual results:

```text
Plan: 6 to add, 0 to change, 0 to destroy.
```

```text
Apply complete! Resources: 6 added, 0 changed, 0 destroyed.
```

### API verification

```bash
curl http://localhost:34250/
curl http://localhost:34250/test-db
```

Actual responses:

```json
{"message":"FastAPI + MySQL running!"}
```

```json
{"db_result":1}
```

Both tests were successful, confirming that the backend was running and could communicate with MySQL.

### Sensitive information

I inspected `terraform.tfstate` and confirmed that the application database password was stored in plain text.

### Observation

Terraform supports implicit and explicit resource dependencies. The `sensitive` attribute hides sensitive values from normal Terraform output but does not encrypt them in the state file. Therefore, state files and files containing credentials should not be committed to GitHub.

## 8. Activity 6: Deploy a Code Change

I added a new endpoint to `app/main.py`:

```python
@app.get("/version")
def version():
    return {"version": "2"}
```

No Terraform configuration changes were required.

### Verification

```bash
terraform plan
terraform apply
```

The plan returned:

```text
Plan: 2 to add, 0 to change, 2 to destroy.
```

The expected replacements were the backend image and backend container because the application code hash had changed.

I tested the new endpoint:

```bash
curl http://localhost:34250/version
```

Actual response:

```json
{"version":"2"}
```

### Observation

Terraform uses file hashes in the `triggers` configuration to detect source code changes. Rebuilding the image and replacing the backend container instead of modifying the running container demonstrates immutable infrastructure.

## 9. Activity 7: Replace the Database Container, Keep the Data

I connected to the MySQL database container and created a table containing a test record.

```sql
CREATE TABLE IF NOT EXISTS lesson_messages (
    id INT PRIMARY KEY,
    message VARCHAR(100) NOT NULL
);

INSERT INTO lesson_messages VALUES (1, 'Hello from Terraform')
ON DUPLICATE KEY UPDATE message = 'Hello from Terraform';
```

I verified the record before replacing the container.

### Forced replacement

```bash
terraform apply -replace="docker_container.database"
```

Actual result:

```text
Apply complete! Resources: 1 added, 0 changed, 1 destroyed.
```

| Attribute | Before | After |
|---|---|---|
| Database container ID | ef6440c11dc2 | f25b5e2b0020 |
| Container name | iac-database | iac-database |
| Docker volume | iac-dbdata | iac-dbdata |

The new database container was running and healthy.

### Data persistence verification

I connected to the new database container and executed:

```sql
SELECT * FROM lesson_messages;
```

Actual result:

```text
+----+----------------------+
| id | message              |
+----+----------------------+
|  1 | Hello from Terraform |
+----+----------------------+
1 row in set (0.00 sec)
```

The original record remained available without being inserted again.

### Final cleanup

```bash
terraform destroy
```

Actual result:

```text
Destroy complete! Resources: 6 destroyed.
```

I verified the cleanup using:

```bash
docker ps -a
docker volume ls
docker network ls
```

The Terraform-managed containers, network and database volume were removed. Resources belonging to other projects remained unaffected.

### Observation

Docker volumes preserve data independently of the container lifecycle. However, destroying a Terraform-managed volume also deletes its stored data.

The `prevent_destroy` lifecycle option can protect important resources from accidental destruction.

## 10. Problems Encountered and Solutions

| Problem | Cause | Solution |
|---|---|---|
| Docker connection error | Terraform could not access the default Docker socket on macOS. | Configured `DOCKER_HOST` using the active Docker context. |
| Initial stack plan contained only three resources | Three resource definitions were left as TODO sections in the starter code. | Completed the missing resource definitions using the lecture examples. |
| Terraform repeatedly prompted for passwords | Required variables had no default or supplied values. | Created a local `terraform.tfvars` file. |

The Docker connection issue was resolved using:

```bash
export DOCKER_HOST=$(docker context inspect --format '{{.Endpoints.docker.Host}}')
```

## 11. Summary of Results

| Activity | Result |
|---|---|
| 1. Your First Terraform Resource | Completed |
| 2. Change and Replace | Completed |
| 3. Detect Drift | Completed |
| 4. Variables, Outputs, and Scaling | Completed |
| 5. Deploy the Stack | Completed |
| 6. Deploy a Code Change | Completed |
| 7. Replace the Database Container, Keep the Data | Completed |

## 12. Conclusion

Through this lab, I learnt how Terraform can be used to manage Docker infrastructure declaratively. I successfully created, replaced, scaled and destroyed resources, deployed a FastAPI and MySQL application, and verified database persistence after container replacement.

The activities also helped me understand the importance of resource dependencies, state management, immutable infrastructure and protecting sensitive information.

All seven activities were completed, and the final infrastructure cleanup was verified.