#!/usr/bin/env bash
# Build the RoomBook image and push it to ECR, tagged with the git commit SHA (never "latest").
# Prints the tag on the last line.
source "$(dirname "$0")/common.sh"
deploy "$P-ecr" "$INFRA/ecr.yaml" >&2
REPO=$(out "$P-ecr" RepositoryUri)
TAG=$(git -C "$ROOT" rev-parse --short=12 HEAD 2>/dev/null || date +%Y%m%d%H%M%S)
if ! aws ecr describe-images --repository-name "${REPO#*/}" --image-ids imageTag="$TAG" >/dev/null 2>&1; then
  aws ecr get-login-password | docker login --username AWS --password-stdin "${REPO%%/*}" >&2
  docker build --platform linux/amd64 -t "$REPO:$TAG" "$ROOT/app" >&2
  docker push "$REPO:$TAG" >&2
fi
echo "$TAG"
