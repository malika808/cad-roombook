#!/usr/bin/env bash
# After Practice 4 is graded: app back to memory storage, then delete the RDS database (keeps the table).
source "$(dirname "$0")/common.sh"
deploy "$P-app-ec2" "$INFRA/app-ec2.yaml" NetworkStackName="$P-network" StorageMode=memory
deploy "$P-data" "$INFRA/data.yaml" NetworkStackName="$P-network" CreateRds=false
echo "RDS deleted. DynamoDB table kept for SIS 2 / SIS 3."
