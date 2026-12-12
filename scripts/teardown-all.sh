#!/usr/bin/env bash
# Delete EVERYTHING of the course (end of semester). Keeps the budget so you still get alerts.
source "$(dirname "$0")/common.sh"
ENV=prod "$(dirname "$0")/sis3-destroy.sh"
for s in roombook-p2-ec2 roombook-p1-iam roombook-github-oidc; do
  aws cloudformation describe-stacks --stack-name "$s" >/dev/null 2>&1 || continue
  echo "deleting $s"; aws cloudformation delete-stack --stack-name "$s"; aws cloudformation wait stack-delete-complete --stack-name "$s"
done
"$(dirname "$0")/p2-teardown.sh" 2>/dev/null || true
echo "Left on purpose: roombook-baseline (budget) and the artifacts bucket roombook-artifacts-*."
