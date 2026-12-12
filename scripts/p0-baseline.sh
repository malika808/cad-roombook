#!/usr/bin/env bash
# Week 1 / SIS 1 baseline: monthly budget with e-mail alerts.   Usage: ./p0-baseline.sh you@example.com
source "$(dirname "$0")/common.sh"
EMAIL="${1:?give your e-mail}"
deploy roombook-baseline "$INFRA/baseline.yaml" Email="$EMAIL" MonthlyLimitUsd=10
aws budgets describe-budgets --account-id "$ACCOUNT_ID" --query 'Budgets[].{Name:BudgetName,Limit:BudgetLimit.Amount}' --output table
