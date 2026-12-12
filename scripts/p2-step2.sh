#!/usr/bin/env bash
# Practice 2, step 3: launch template from the AMI + Auto Scaling group behind an ALB.
#   Usage: ./p2-step2.sh ami-0123...
source "$(dirname "$0")/common.sh"
AMI="${1:?give the AMI id}"
VPC=$(aws ec2 describe-vpcs --filters Name=isDefault,Values=true --query 'Vpcs[0].VpcId' --output text)
SUBNETS=$(aws ec2 describe-subnets --filters Name=vpc-id,Values="$VPC" Name=default-for-az,Values=true Name=availability-zone,Values=us-east-1a,us-east-1b \
  --query 'Subnets[0:2].SubnetId' --output text | tr '\t' ',')
deploy roombook-p2-ec2 "$INFRA/ec2-practice2.yaml" VpcId="$VPC" SubnetIds="$SUBNETS" CustomAmiId="$AMI"
URL=$(out roombook-p2-ec2 AppUrl)
echo "App URL: $URL   (targets need ~1-2 minutes to become healthy)"
for i in 1 2 3 4 5 6; do curl -s "$URL/api/info"; echo; sleep 1; done
