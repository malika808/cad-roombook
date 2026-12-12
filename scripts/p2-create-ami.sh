#!/usr/bin/env bash
# Practice 2, step 2: custom AMI from the builder instance.
source "$(dirname "$0")/common.sh"
ID=$(out roombook-p2-ec2 BuilderInstanceId)
AMI=$(aws ec2 create-image --instance-id "$ID" --name "roombook-$(date +%Y%m%d-%H%M)" \
  --description "Amazon Linux 2023 + RoomBook app" --query ImageId --output text)
echo "AMI $AMI is being created (the instance reboots once for a consistent disk)..."
aws ec2 wait image-available --image-ids "$AMI"
echo "AMI ready: $AMI   ->   ./p2-step2.sh $AMI"
