#!/usr/bin/env bash
# SIS 1: custom VPC (2 AZ, public + private) and the app in an ASG behind an ALB.
source "$(dirname "$0")/common.sh"
deploy "$P-network" "$INFRA/network.yaml" NatMode=single EnableFlowLogs=true
deploy "$P-app-ec2" "$INFRA/app-ec2.yaml" NetworkStackName="$P-network"
URL=$(out "$P-app-ec2" AppUrl)
echo "App: $URL  (first boot installs the app: allow ~3 minutes)"
