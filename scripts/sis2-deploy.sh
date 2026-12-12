#!/usr/bin/env bash
# SIS 2: HTTP API + Lambda (version + alias) + Step Functions, front end on S3/CloudFront.
# Needs: $P-site (Practice 3) and $P-data (Practice 4; RDS may already be deleted).
source "$(dirname "$0")/common.sh"
aws cloudformation describe-stacks --stack-name "$P-data" >/dev/null 2>&1 || \
  deploy "$P-data" "$INFRA/data.yaml" NetworkStackName="$P-network" CreateRds=false
aws cloudformation describe-stacks --stack-name "$P-site" >/dev/null 2>&1 || deploy "$P-site" "$INFRA/static-site.yaml"
package_and_deploy "$P-serverless" "$INFRA/serverless.yaml" DataStackName="$P-data" SiteStackName="$P-site"
API=$(out "$P-serverless" ApiUrl)
"$(dirname "$0")/publish-frontend.sh" "$API"
echo "API: $API"
