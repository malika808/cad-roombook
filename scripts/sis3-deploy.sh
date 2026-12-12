#!/usr/bin/env bash
# SIS 3 - the whole container + messaging system from templates, ONE command:
#     ENV=prod    ./scripts/sis3-deploy.sh
#     ENV=defence ./scripts/sis3-deploy.sh      <- reproducibility test: a second, independent copy
# Stacks: network -> data -> messaging -> ecr (+ image) -> app (ECS Fargate in PRIVATE subnets).
source "$(dirname "$0")/common.sh"
deploy "$P-network" "$INFRA/network.yaml" NatMode=single
deploy "$P-data" "$INFRA/data.yaml" NetworkStackName="$P-network" CreateRds=false
package_and_deploy "$P-messaging" "$INFRA/messaging.yaml" AlertEmail="${ALERT_EMAIL:-}"
TAG=$("$(dirname "$0")/build-push.sh" | tail -1)
deploy "$P-app" "$INFRA/ecs-app.yaml" NetworkStackName="$P-network" EcrStackName="$P-ecr" \
  DataStackName="$P-data" ImageTag="$TAG" TasksInPublicSubnets=false PublishEvents=1
URL=$(out "$P-app" ServiceUrl)
echo; echo "Deployed $ENV with image $TAG"; echo "Service: $URL"
T=$(date -u -d tomorrow +%F)
curl -s -X POST "$URL/api/bookings" -H 'Content-Type: application/json' \
  -d "{\"roomId\":\"TOLE-BI-420\",\"slot\":\"${T}T18\",\"userId\":\"malika@kbtu.kz\"}"; echo
