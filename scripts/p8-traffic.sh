#!/usr/bin/env bash
# Practice 8: generate traffic for the dashboard, traces and metrics (both APIs), plus a few errors.
source "$(dirname "$0")/common.sh"
APP=$(out "$P-app" ServiceUrl); API=$(out "$P-serverless" ApiUrl)
T=$(date -u -d tomorrow +%F)
for i in $(seq 1 60); do
  room=$(shuf -n1 -e LIB-101 LIB-102 MAIN-305 TOLE-BI-420); h=$(printf %02d $((RANDOM % 14 + 8)))
  curl -s -o /dev/null -w "%{http_code} " -X POST "$APP/api/bookings" -H 'Content-Type: application/json' \
    -d "{\"roomId\":\"$room\",\"slot\":\"${T}T$h\",\"userId\":\"student$i@kbtu.kz\"}"
  curl -s -o /dev/null -w "%{http_code} " -X POST "$API/bookings" -H 'Content-Type: application/json' \
    -d "{\"roomId\":\"$room\",\"slot\":\"${T}T$h\",\"userId\":\"student$i@kbtu.kz\"}"
  curl -s -o /dev/null "$APP/api/bookings?room=$room&date=$T"; curl -s -o /dev/null "$API/bookings?user=student$i@kbtu.kz"
  [ $((i % 10)) -eq 0 ] && curl -s -o /dev/null -X POST "$APP/api/bookings" -d 'not json'   # validation errors
done; echo
