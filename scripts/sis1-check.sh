#!/usr/bin/env bash
# SIS 1 evidence: the ALB spreads requests over instances in two AZs; instances have no public IP.
source "$(dirname "$0")/common.sh"
URL=$(out "$P-app-ec2" AppUrl)
echo "== 8 requests through the ALB (look at the host names)"
for i in $(seq 1 8); do curl -s "$URL/api/info"; echo; done
ASG=$(out "$P-app-ec2" AutoScalingGroupName)
IDS=$(aws autoscaling describe-auto-scaling-groups --auto-scaling-group-names "$ASG" --query 'AutoScalingGroups[0].Instances[].InstanceId' --output text)
echo "== instances: subnet, AZ, private IP, public IP (must be None)"
aws ec2 describe-instances --instance-ids $IDS --query 'Reservations[].Instances[].[InstanceId,SubnetId,Placement.AvailabilityZone,PrivateIpAddress,PublicIpAddress]' --output table
echo "== route tables of the VPC"
VPC=$(out "$P-network" VpcId)
aws ec2 describe-route-tables --filters Name=vpc-id,Values="$VPC" \
  --query 'RouteTables[].{Name:Tags[?Key==`Name`]|[0].Value,Routes:Routes[].[DestinationCidrBlock,GatewayId||NatGatewayId]}' --output json
