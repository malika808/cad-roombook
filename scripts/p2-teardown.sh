#!/usr/bin/env bash
# Practice 2 clean-up: the stack deletes the ASG first, then the ALB. Then remove the AMI + snapshot.
source "$(dirname "$0")/common.sh"
aws cloudformation delete-stack --stack-name roombook-p2-ec2
aws cloudformation wait stack-delete-complete --stack-name roombook-p2-ec2
for AMI in $(aws ec2 describe-images --owners self --filters "Name=name,Values=roombook-*" --query 'Images[].ImageId' --output text); do
  SNAP=$(aws ec2 describe-images --image-ids "$AMI" --query 'Images[0].BlockDeviceMappings[0].Ebs.SnapshotId' --output text)
  aws ec2 deregister-image --image-id "$AMI" && aws ec2 delete-snapshot --snapshot-id "$SNAP"
  echo "deleted $AMI and $SNAP"
done
