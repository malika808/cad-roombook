#!/usr/bin/env bash
# Shared settings for every RoomBook script. Source it:  source "$(dirname "$0")/common.sh"
set -euo pipefail

export AWS_REGION="${AWS_REGION:-us-east-1}"     # pick one Region for the whole semester
export AWS_DEFAULT_REGION="$AWS_REGION"
ENV="${ENV:-prod}"                               # SIS 3 defence: ENV=defence deploys a second copy
OWNER="${OWNER:-malika}"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
INFRA="$ROOT/infra"
P="roombook-$ENV"                                # stack name prefix

ACCOUNT_ID="$(aws sts get-caller-identity --query Account --output text)"

# deploy STACK TEMPLATE [Key=Value ...]
deploy() {
  local stack="$1" template="$2"; shift 2
  echo ">>> deploying $stack from $(basename "$template")"
  aws cloudformation deploy \
    --stack-name "$stack" \
    --template-file "$template" \
    --capabilities CAPABILITY_IAM CAPABILITY_NAMED_IAM CAPABILITY_AUTO_EXPAND \
    --no-fail-on-empty-changeset \
    --tags Project=RoomBook Environment="$ENV" Owner="$OWNER" \
    ${1:+--parameter-overrides "$@"}
}

# out STACK OUTPUT_KEY  -> prints the output value
out() {
  aws cloudformation describe-stacks --stack-name "$1" \
    --query "Stacks[0].Outputs[?OutputKey=='$2'].OutputValue" --output text
}

# S3 bucket where "aws cloudformation package" uploads Lambda code (created once, private)
artifacts_bucket() {
  local b="roombook-artifacts-$ACCOUNT_ID-$AWS_REGION"
  if ! aws s3api head-bucket --bucket "$b" >/dev/null 2>&1; then
    if [ "$AWS_REGION" = "us-east-1" ]; then aws s3api create-bucket --bucket "$b" >/dev/null
    else aws s3api create-bucket --bucket "$b" --create-bucket-configuration LocationConstraint="$AWS_REGION" >/dev/null; fi
    aws s3api put-public-access-block --bucket "$b" --public-access-block-configuration \
      BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true >/dev/null
    aws s3api put-bucket-lifecycle-configuration --bucket "$b" --lifecycle-configuration \
      '{"Rules":[{"ID":"expire","Status":"Enabled","Filter":{},"Expiration":{"Days":30}}]}'  >/dev/null
  fi
  echo "$b"
}

# package_and_deploy STACK TEMPLATE [Key=Value ...]  (for SAM templates with local CodeUri)
package_and_deploy() {
  local stack="$1" template="$2"; shift 2
  local packaged; packaged="$(mktemp --suffix .yaml)"
  aws cloudformation package --template-file "$template" \
    --s3-bucket "$(artifacts_bucket)" --s3-prefix "$stack" --output-template-file "$packaged" >/dev/null
  deploy "$stack" "$packaged" "$@"
}
