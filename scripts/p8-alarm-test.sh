#!/usr/bin/env bash
# Practice 8: show an alarm going to ALARM and the e-mail arriving.
#  Real path: a poison message reaches the DLQ (~15 min).  Quick path: set-alarm-state (tests the notification).
source "$(dirname "$0")/common.sh"
ALARM=$(out "$P-observability" DlqAlarmName)
python3 -c 'import json; print(json.dumps([{"Source":"roombook.api","DetailType":"BookingCreated","Detail":json.dumps({"bookingId":"POISON-P8","userId":"fail@test.kz"})}]))' > /tmp/poison.json
aws events put-events --entries file:///tmp/poison.json --query FailedEntryCount --output text
echo "Poison message sent. The DLQ alarm '$ALARM' goes to ALARM in about 15 minutes."
echo "Quick notification test now:"
aws cloudwatch set-alarm-state --alarm-name "$ALARM" --state-value ALARM --state-reason "Practice 8 notification test"
aws cloudwatch describe-alarms --alarm-names "$ALARM" --query 'MetricAlarms[0].[AlarmName,StateValue,StateReason]' --output table
