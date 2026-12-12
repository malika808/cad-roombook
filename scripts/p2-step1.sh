#!/usr/bin/env bash
# Practice 2, step 1: builder instance in the default VPC; user data installs RoomBook.
source "$(dirname "$0")/common.sh"
VPC=$(aws ec2 describe-vpcs --filters Name=isDefault,Values=true --query 'Vpcs[0].VpcId' --output text)
SUBNETS=$(aws ec2 describe-subnets --filters Name=vpc-id,Values="$VPC" Name=default-for-az,Values=true Name=availability-zone,Values=us-east-1a,us-east-1b \
  --query 'Subnets[0:2].SubnetId' --output text | tr '\t' ',')
deploy roombook-p2-ec2 "$INFRA/ec2-practice2.yaml" VpcId="$VPC" SubnetIds="$SUBNETS" CustomAmiId=""
ID=$(out roombook-p2-ec2 BuilderInstanceId)
echo "Builder instance: $ID - waiting for status checks..."
aws ec2 wait instance-status-ok --instance-ids "$ID"
echo "Ready. Check the app from inside (Session Manager) or run ./p2-create-ami.sh"
