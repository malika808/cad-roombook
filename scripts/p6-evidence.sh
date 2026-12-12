#!/usr/bin/env bash
# Practice 6 evidence: URL answers, task definition JSON, healthy targets.
source "$(dirname "$0")/common.sh"
URL=$(out "$P-app" ServiceUrl)
curl -s "$URL/health"; echo; curl -s "$URL/api/info"; echo
aws ecs describe-task-definition --task-definition "$(out "$P-app" TaskDefinitionArn)" \
  --query 'taskDefinition' > "$ROOT/evidence-p6-taskdef.json"
echo "Task definition saved to evidence-p6-taskdef.json - image: $(python3 -c "import json;print(json.load(open('$ROOT/evidence-p6-taskdef.json'))['containerDefinitions'][0]['image'])")"
TG=$(aws ecs describe-services --cluster "$(out "$P-app" ClusterName)" --services "$(out "$P-app" ServiceName)" --query 'services[0].loadBalancers[0].targetGroupArn' --output text)
aws elbv2 describe-target-health --target-group-arn "$TG" --query 'TargetHealthDescriptions[].[Target.Id,TargetHealth.State]' --output table
