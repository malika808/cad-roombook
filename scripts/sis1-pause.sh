#!/usr/bin/env bash
# Stop paying for SIS 1 between labs: delete the app stack and the NAT gateway (VPC itself is free).
source "$(dirname "$0")/common.sh"
aws cloudformation delete-stack --stack-name "$P-app-ec2" && aws cloudformation wait stack-delete-complete --stack-name "$P-app-ec2"
deploy "$P-network" "$INFRA/network.yaml" NatMode=none EnableFlowLogs=false
echo "Paused. Run ./sis1-deploy.sh to bring everything back."
