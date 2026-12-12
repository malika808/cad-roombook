#!/usr/bin/env bash
# SIS 2 evidence: API calls, a successful and a rejected workflow run, version + alias, backups.
source "$(dirname "$0")/common.sh"
API=$(out "$P-serverless" ApiUrl); SM=$(out "$P-serverless" StateMachineArn)
T=$(date -u -d tomorrow +%F)
echo "== rooms";              curl -s "$API/rooms"; echo
echo "== book (202)";         curl -s -X POST "$API/bookings" -H 'Content-Type: application/json' -d "{\"roomId\":\"MAIN-305\",\"slot\":\"${T}T13\",\"userId\":\"malika@kbtu.kz\"}"; echo
echo "== same again (idempotent: still one execution)"
curl -s -X POST "$API/bookings" -H 'Content-Type: application/json' -d "{\"roomId\":\"MAIN-305\",\"slot\":\"${T}T13\",\"userId\":\"malika@kbtu.kz\"}"; echo
echo "== invalid (400)";      curl -s -X POST "$API/bookings" -H 'Content-Type: application/json' -d '{"roomId":"GYM","slot":"x","userId":"y"}'; echo
sleep 4
echo "== read back";          curl -s "$API/bookings/MAIN-305/${T}T13"; echo
curl -s "$API/bookings?user=malika@kbtu.kz"; echo
echo "== last workflow runs"
aws stepfunctions list-executions --state-machine-arn "$SM" --max-items 5 --query 'executions[].[name,status]' --output table
FN=$(out "$P-serverless" ApiFunctionName)
echo "== Lambda versions and alias"
aws lambda list-versions-by-function --function-name "$FN" --query 'Versions[].Version' --output text
aws lambda get-alias --function-name "$FN" --name live --query '{Alias:Name,Version:FunctionVersion}' --output table
TABLE=$(out "$P-data" BookingsTableName)
echo "== DynamoDB backups (PITR)"
aws dynamodb describe-continuous-backups --table-name "$TABLE" --query 'ContinuousBackupsDescription.PointInTimeRecoveryDescription' --output table
