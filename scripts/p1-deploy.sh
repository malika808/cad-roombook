#!/usr/bin/env bash
# Practice 1: IAM group + user + role + secret.   Usage: ./p1-deploy.sh
source "$(dirname "$0")/common.sh"
deploy roombook-p1-iam "$INFRA/iam-practice1.yaml"
echo; echo "Role ARN:   $(out roombook-p1-iam RoleArn)"
echo "Secret ARN: $(out roombook-p1-iam SecretArn)"
echo "Next: give the user a console password (docs/practice-1.md, step 4), sign in as malika-dev, run p1-demo.sh in CloudShell."
