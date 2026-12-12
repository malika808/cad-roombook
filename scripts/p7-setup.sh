#!/usr/bin/env bash
# Practice 7: OIDC provider + deploy role for GitHub Actions.
#   Usage: ./p7-setup.sh [OWNER_ID REPO_ID]   (IDs only for repos created after 15 July 2026)
source "$(dirname "$0")/common.sh"
EXISTS=$(aws iam list-open-id-connect-providers --query "length(OpenIDConnectProviderList[?ends_with(Arn, 'token.actions.githubusercontent.com')])" --output text)
deploy roombook-github-oidc "$INFRA/github-oidc.yaml" GitHubOwner=GITHUB_LOGIN GitHubRepo=cad-roombook \
  OwnerId="${1:-}" RepoId="${2:-}" CreateOidcProvider=$([ "$EXISTS" = 0 ] && echo true || echo false)
cat <<MSG

Now in GitHub -> repo Settings:
  Environments -> New environment: production
  Secrets and variables -> Actions -> Variables (NOT secrets, nothing here is secret):
    AWS_REGION          = $AWS_REGION
    DEPLOY_ROLE_ARN     = $(out roombook-github-oidc DeployRoleArn)
    CFN_EXEC_ROLE_ARN   = $(out roombook-github-oidc CfnExecutionRoleArn)
    ECR_REPO_URI        = $(out "$P-ecr" RepositoryUri 2>/dev/null || echo "<run sis3-deploy.sh first>")
    STACK_PREFIX        = $P
MSG
