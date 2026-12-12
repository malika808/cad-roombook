#!/usr/bin/env bash
# Practice 5: EventBridge rule -> SQS (+DLQ) -> idempotent Lambda consumer, with DLQ alarm.
#   Usage: ./p5-deploy.sh [alert-email]
source "$(dirname "$0")/common.sh"
package_and_deploy "$P-messaging" "$INFRA/messaging.yaml" AlertEmail="${1:-}"
aws sqs get-queue-attributes --queue-url "$(out "$P-messaging" QueueUrl)" \
  --attribute-names VisibilityTimeout RedrivePolicy MessageRetentionPeriod --output json
