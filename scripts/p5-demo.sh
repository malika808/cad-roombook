#!/usr/bin/env bash
# Practice 5 evidence:
#  A) the same BookingCreated event sent twice -> one confirmation + one "duplicate skipped"
#  B) a poison message -> 5 attempts -> DLQ -> alarm -> redrive after "fixing"
source "$(dirname "$0")/common.sh"
FN=$(out "$P-messaging" ConsumerFunctionName); DLQ=$(out "$P-messaging" DlqUrl)
ID="LIB-101#$(date -u -d tomorrow +%F)T$(printf %02d $((RANDOM % 12 + 8)))-demo$RANDOM"
event() {  # put one BookingCreated event on the default bus
  local f; f=$(mktemp)
  python3 -c 'import json,sys; print(json.dumps([{"Source":"roombook.api","DetailType":"BookingCreated","Detail":json.dumps({"bookingId":sys.argv[1],"userId":sys.argv[2]})}]))' "$1" "$2" > "$f"
  aws events put-events --entries "file://$f" --query FailedEntryCount --output text
}
echo "== A) duplicate delivery of $ID"
event "$ID" malika@kbtu.kz; event "$ID" malika@kbtu.kz
sleep 25
aws logs filter-log-events --log-group-name "/aws/lambda/$FN" --start-time $(( ($(date +%s) - 120) * 1000 )) \
  --filter-pattern "\"$ID\"" --query 'events[].message' --output text | tr '\t' '\n'
echo; echo "== B) poison message (userId fail@test.kz) - takes ~15 minutes to reach the DLQ (5 receives x 190 s visibility)"
event "POISON-$RANDOM" fail@test.kz
echo "Check later:"
echo "  aws sqs get-queue-attributes --queue-url $DLQ --attribute-names ApproximateNumberOfMessages"
echo "  aws cloudwatch describe-alarms --alarm-name-prefix $P-messaging --query 'MetricAlarms[].[AlarmName,StateValue]'"
echo "Redrive (after the fix) - sends DLQ messages back to the source queue:"
echo "  aws sqs start-message-move-task --source-arn $(out "$P-messaging" DlqArn)"
