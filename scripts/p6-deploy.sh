#!/usr/bin/env bash
# Practice 6: image -> ECR -> ECS Fargate service behind an ALB.
# Lab shortcut from the lecture: tasks in PUBLIC subnets with public IPs (no NAT needed).
source "$(dirname "$0")/common.sh"
aws cloudformation describe-stacks --stack-name "$P-network" >/dev/null 2>&1 || deploy "$P-network" "$INFRA/network.yaml" NatMode=none
aws cloudformation describe-stacks --stack-name "$P-data" >/dev/null 2>&1 || deploy "$P-data" "$INFRA/data.yaml" NetworkStackName="$P-network"
TAG=$("$(dirname "$0")/build-push.sh" | tail -1)
deploy "$P-app" "$INFRA/ecs-app.yaml" NetworkStackName="$P-network" EcrStackName="$P-ecr" DataStackName="$P-data" \
  ImageTag="$TAG" TasksInPublicSubnets=true PublishEvents=0
URL=$(out "$P-app" ServiceUrl); echo "Service: $URL"
"$(dirname "$0")/p6-evidence.sh"
