#!/usr/bin/env bash
# Practice 1 evidence. Run in CloudShell while signed in as the IAM user malika-dev.
#   Usage: ./p1-demo.sh <RoleArn>
set -euo pipefail
ROLE_ARN="${1:?give the RoleArn printed by p1-deploy.sh}"
echo "== 1. Who am I before assuming the role?"
aws sts get-caller-identity
echo "== 2. The user alone cannot read the secret (expected: AccessDenied)"
aws secretsmanager get-secret-value --secret-id roombook/dev/app-secret --query Name 2>&1 | tail -1 || true
echo "== 3. Assume the role (session name says who and why: it appears in CloudTrail)"
read -r AK SK ST < <(aws sts assume-role --role-arn "$ROLE_ARN" --role-session-name malika-practice1 \
  --duration-seconds 900 --query 'Credentials.[AccessKeyId,SecretAccessKey,SessionToken]' --output text)
export AWS_ACCESS_KEY_ID="$AK" AWS_SECRET_ACCESS_KEY="$SK" AWS_SESSION_TOKEN="$ST"
aws sts get-caller-identity
echo "== 4. Now the secret can be read (only the keys are shown, never the password itself)"
aws secretsmanager get-secret-value --secret-id roombook/dev/app-secret --query SecretString --output text \
  | python3 -c 'import json,sys; s=json.load(sys.stdin); print({k: ("*" * 8 if k == "password" else v) for k, v in s.items()})'
echo "== 5. The role cannot do anything else (expected: AccessDenied)"
aws s3 ls 2>&1 | tail -1 || true
