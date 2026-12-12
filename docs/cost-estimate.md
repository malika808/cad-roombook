# Cost estimate — RoomBook (SIS 4)

Method from week 13, slide 28: list every service on the request path, units per request, unit price, multiply; then add the fixed monthly costs.

**Region:** US East (N. Virginia) us-east-1. **Month:** 730 hours. **Load:** 100,000 API requests per month, 30 % of them are new bookings (30,000).
**Environment:** one production copy of the SIS 3 stack (ECS Fargate, 2 tasks, private subnets, 1 NAT gateway, 1 ALB) plus the SIS 2 serverless API.
Unit prices: lecture slides (week 13, verified Nov 2026) and the AWS pricing pages; re-check in the AWS Pricing Calculator before submitting.

| Service | Item | Quantity | Unit | Unit price ($) | Monthly ($) |
|---|---|---:|---|---:|---:|
| **Fixed costs** (paid even with zero users) | | | | | |
| VPC | NAT Gateway (1, single-AZ) | 730.0 | hour | 0.045 | 32.85 |
| ELB | Application Load Balancer | 730.0 | hour | 0.0225 | 16.43 |
| ELB | ALB capacity (~0.1 LCU average) | 73.0 | LCU-hour | 0.008 | 0.58 |
| VPC | Public IPv4 (NAT EIP + 2 ALB nodes) | 2,190.0 | IP-hour | 0.005 | 10.95 |
| Fargate | 2 tasks x 0.25 vCPU (x86) | 365.0 | vCPU-hour | 0.04048 | 14.78 |
| Fargate | 2 tasks x 0.5 GB | 730.0 | GB-hour | 0.004445 | 3.24 |
| ECR | Image storage (10 images x 0.06 GB) | 0.6 | GB-month | 0.1 | 0.06 |
| **Variable costs** (grow with requests) | | | | | |
| API Gateway | HTTP API requests | 100,000.0 | request | 0.000001 | 0.10 |
| Lambda | Requests (api + validate + consumer) | 160,000.0 | request | 0.0000002 | 0.03 |
| Lambda | Duration 256 MB arm64, ~100 ms | 4,000.0 | GB-second | 0.00001333 | 0.05 |
| Step Functions | Standard, 5 transitions per booking | 150,000.0 | transition | 0.000025 | 3.75 |
| DynamoDB | Write request units (3 per booking) | 90,000.0 | WRU | 0.00000063 | 0.06 |
| DynamoDB | Read request units | 70,000.0 | RRU | 0.00000012 | 0.01 |
| EventBridge | Custom events | 30,000.0 | event | 0.000001 | 0.03 |
| SQS | Requests (send, receive, delete) | 90,000.0 | request | 0.0000004 | 0.04 |
| CloudWatch Logs | Ingestion (~1 KB per request, 2 lines) | 0.1 | GB | 0.5 | 0.05 |
| CloudWatch Logs | Storage | 0.1 | GB-month | 0.03 | 0.00 |
| X-Ray | Traces (first 100,000 free) | within free tier | trace | 0.000005 | 0.00 |
| CloudWatch | 5 custom metrics, 6 alarms, 1 dashboard (free tier: 10/10/3) | within free tier | - | - | 0.00 |
| S3 + CloudFront | Static site, ~1 GB transfer (always-free tier) | within free tier | - | - | 0.00 |
| | **Fixed total** | | | | **78.89** |
| | **Variable total** | | | | **4.12** |
| | **Total per month** | | | | **83.01** |

## What the numbers say

- About 95 % of the bill is fixed. The NAT gateway alone is 32.85 $, more than all compute.
- The variable part is about 4 $ per 100,000 requests, and most of it is Step Functions Standard (0.025 $ per 1,000 state transitions). An Express workflow would cost a few cents instead, but loses the exactly-once execution name that makes our POST idempotent.
- The serverless path alone (API Gateway + Lambda + DynamoDB + logs + traces) is about 3.83 $ per million requests (week 13, slide 28): under 0.40 $ at our load.
- Free tier covers custom metrics (5 of 10), alarms (6 of 10), the dashboard (1 of 3), X-Ray (100,000 traces) and CloudFront (1 TB).

## How to make it cheaper

| Change | Saving per month | Trade-off |
|---|---:|---|
| Delete the stack between labs (IaC makes it a 10-minute redeploy) | ~79 $ | not running |
| Fargate tasks in public subnets, no NAT | ~29 $ (NAT and its IP 36.50 $, minus 2 task IPs 7.30 $) | tasks get public IPs; the SG still blocks inbound |
| VPC interface endpoints for ECR, logs, EventBridge instead of NAT | ~10 $ net | ~7 $ per endpoint per month, more templates |
| Fargate Spot for the API tasks | up to 70 % of 18 $ | a task can be stopped with 2 minutes notice |
| One task instead of two at night | ~9 $ | less redundancy |

## Other environments

- **defence copy** (SIS 3 test): same fixed cost while it runs, about 0.11 $ per hour. Delete right after the defence.
- **SIS 1 EC2 version**: about 77 $/month if left running (week 4, slide 29). Paused with `scripts/sis1-pause.sh`.
- **Practice 4 RDS Multi-AZ db.t4g.micro**: about 0.032 $/hour, about 25 $/month. Deleted after the practice.

## Measuring the real cost

All stacks are tagged `Project=RoomBook`, `Environment=<prod|defence>`, `Owner=malika`. After activating these as cost allocation tags, Cost Explorer → Group by Tag: Environment shows the cost of each copy. The budget `roombook-baseline-monthly` (10 $) e-mails at 50 %, 100 % and 80 % forecast.
