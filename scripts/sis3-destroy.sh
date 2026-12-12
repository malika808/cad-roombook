#!/usr/bin/env bash
# Delete one environment in reverse order.   ENV=defence ./scripts/sis3-destroy.sh
source "$(dirname "$0")/common.sh"
for s in observability app ecr messaging serverless app-ec2 data site network; do
  if aws cloudformation describe-stacks --stack-name "$P-$s" >/dev/null 2>&1; then
    echo "deleting $P-$s"
    if [ "$s" = site ]; then   # buckets must be empty (all versions) before CloudFormation can delete them
      for b in $(out "$P-site" SiteBucketName) $(out "$P-site" FilesBucketName); do
        python3 -c "import boto3,sys; boto3.resource('s3').Bucket(sys.argv[1]).object_versions.delete()" "$b"
      done
    fi
    aws cloudformation delete-stack --stack-name "$P-$s"
    aws cloudformation wait stack-delete-complete --stack-name "$P-$s"
  fi
done
echo "Done. Check Cost Explorer tomorrow: tag Environment=$ENV should show no new cost."
