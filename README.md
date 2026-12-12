# RoomBook — Cloud Application Development (KBTU, Fall 2026)

**Student:** Malika Rakhym · **Course:** Cloud Application Development · **Cloud:** AWS, us-east-1

RoomBook is a small service for booking a university study room for one hour. It is the course project:
every practice and SIS adds one AWS layer to the same application, and everything is deployed from
templates in this repository.

## Assignments

| Week | Work | What it adds | Template | Run | Guide (RU) |
|---|---|---|---|---|---|
| 1 | Baseline | budget alert | `infra/baseline.yaml` | `scripts/p0-baseline.sh EMAIL` | `docs/00-setup.md` |
| 2 | Practice 1 | IAM group, user, role, secret | `infra/iam-practice1.yaml` | `scripts/p1-deploy.sh`, `p1-demo.sh` | `docs/practice-1.md` |
| 3 | Practice 2 | EC2 user data, AMI, launch template, ASG + ALB | `infra/ec2-practice2.yaml` | `p2-step1.sh` → `p2-create-ami.sh` → `p2-step2.sh AMI` → `p2-selfheal.sh` | `docs/practice-2.md` |
| 4 | **SIS 1** | custom VPC (2 AZ), app in private subnets behind ALB | `infra/network.yaml`, `infra/app-ec2.yaml` | `scripts/sis1-deploy.sh` | `docs/sis-1.md` |
| 5 | Practice 3 | private S3 + CloudFront OAC, presigned URL | `infra/static-site.yaml` | `scripts/p3-deploy.sh`, `p3-presigned.py` | `docs/practice-3.md` |
| 6 | Practice 4 | RDS Multi-AZ + secret, DynamoDB + GSI | `infra/data.yaml` | `scripts/p4-deploy.sh`, `p4-dynamodb-demo.py` | `docs/practice-4.md` |
| 8 | **SIS 2** | HTTP API + Lambda (version/alias) + Step Functions | `infra/serverless.yaml` (SAM) | `scripts/sis2-deploy.sh` | `docs/sis-2.md` |
| 9 | Practice 5 | EventBridge → SQS + DLQ → idempotent consumer | `infra/messaging.yaml` (SAM) | `scripts/p5-deploy.sh`, `p5-demo.sh` | `docs/practice-5.md` |
| 10 | Practice 6 | Docker → ECR → ECS Fargate behind ALB | `infra/ecr.yaml`, `infra/ecs-app.yaml` | `scripts/p6-deploy.sh` | `docs/practice-6.md` |
| 11 | **SIS 3** | all of it as code, reproducible | all of the above | `ENV=prod scripts/sis3-deploy.sh` | `docs/sis-3.md` |
| 12 | Practice 7 | GitHub Actions + OIDC pipeline | `infra/github-oidc.yaml`, `.github/workflows/deploy.yml` | `scripts/p7-setup.sh` | `docs/practice-7.md` |
| 13 | Practice 8 | metrics, Logs Insights, alarms, dashboard, X-Ray | `infra/observability.yaml` | `scripts/p8-deploy.sh EMAIL` | `docs/practice-8.md` |
| 14 | **SIS 4** | pipeline + observability + cost estimate | — | — | `docs/sis-4.md`, `docs/cost-estimate.md` |

## Deploy (SIS 3: one command)

Run in AWS CloudShell (it already has the AWS CLI, git, Python and Docker):

```bash
git clone https://github.com/GITHUB_LOGIN/cad-roombook.git && cd cad-roombook
ENV=prod ./scripts/sis3-deploy.sh
```

A second, independent copy (reproducibility test): `ENV=defence ./scripts/sis3-deploy.sh`.
Delete a copy: `ENV=defence ./scripts/sis3-destroy.sh`.

## Repository layout

```
app/            Flask app (EC2 and ECS), Dockerfile, tests
lambdas/src/    Lambda functions: api, validate_task (Step Functions), consumer (SQS)
frontend/       static site for S3 + CloudFront
infra/          CloudFormation / SAM templates (cfn-lint clean)
scripts/        deploy, evidence and teardown scripts
observability/  exported CloudWatch dashboard JSON (Practice 8)
diagrams/       architecture diagrams
docs/           step-by-step guides (Russian) and the cost estimate
.github/        CI/CD workflow
```

## API

| Method | Path (container: `/api/...`) | Description |
|---|---|---|
| GET | `/health` | health check for the load balancer |
| GET | `/api/info` | which instance or task answered, version, storage |
| GET | `/rooms` | list of rooms |
| GET | `/bookings?room=LIB-101&date=2026-12-10` | bookings of a room on a day (DynamoDB Query) |
| GET | `/bookings?user=me@kbtu.kz` | bookings of a student (Query on GSI `ByUser`) |
| POST | `/bookings` `{"roomId","slot":"2026-12-10T14","userId"}` | create a booking (201 container / 202 serverless, 409 if taken) |

## Design rules followed

- No access keys anywhere: EC2, ECS tasks, Lambda and GitHub Actions use IAM roles.
- No passwords in code or templates: RDS keeps its own password in Secrets Manager.
- Stateless compute; all state is in DynamoDB / RDS / S3.
- Every async arrow has a DLQ and an alarm; every consumer is idempotent (key: `bookingId`).
- Images are tagged with the commit SHA in an immutable ECR repository.
- Structured JSON logs with a correlation id; every log group has a retention period.
- Every stack is tagged `Project`, `Environment`, `Owner` for cost allocation.

## Logs Insights queries (Practice 8)

Errors by type (app + Lambda log groups):
```
fields @timestamp, level, errorType, msg, correlationId
| filter level in ["ERROR", "WARN"]
| stats count(*) as errors by errorType
| sort errors desc
```
p95 latency per route (container log group):
```
filter msg = "request"
| stats count(*) as requests, pct(latencyMs, 95) as p95_ms, avg(latencyMs) as avg_ms by method, route
| sort p95_ms desc
```

## Tests

```bash
pip install -r app/requirements-dev.txt cfn-lint
python -m pytest -q app/tests && python -m pytest -q lambdas/tests
cfn-lint infra/*.yaml
```

## Cost

About 83 $ per month if the production stack runs all month (79 $ of it is fixed: NAT gateway, ALB,
Fargate, public IPv4). See `docs/cost-estimate.md`. Rule for labs: build, screenshot, delete.
