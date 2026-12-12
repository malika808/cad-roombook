#!/usr/bin/env bash
# Practice 8 / SIS 4: alarms + SNS + dashboard + saved Logs Insights queries.
#   Usage: ./p8-deploy.sh you@example.com      (confirm the SNS e-mail afterwards!)
source "$(dirname "$0")/common.sh"
deploy "$P-observability" "$INFRA/observability.yaml" AlertEmail="${1:?e-mail}" \
  AppStackName="$P-app" MessagingStackName="$P-messaging" ServerlessStackName="$P-serverless"
mkdir -p "$ROOT/observability"
aws cloudwatch get-dashboard --dashboard-name "$P-observability-roombook" --query DashboardBody --output text \
  | python3 -m json.tool > "$ROOT/observability/dashboard.json"
echo "Dashboard: $(out "$P-observability" DashboardUrl)"
echo "Dashboard JSON exported to observability/dashboard.json - commit it."
