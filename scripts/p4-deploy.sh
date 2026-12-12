#!/usr/bin/env bash
# Practice 4: DynamoDB table (+GSI) and Multi-AZ RDS in private subnets, then switch the EC2 app to RDS.
# Needs SIS 1 (network + app-ec2) running.  Takes ~15 minutes (Multi-AZ RDS is slow to create).
source "$(dirname "$0")/common.sh"
APP_SG=$(out "$P-app-ec2" AppSecurityGroupId)
deploy "$P-data" "$INFRA/data.yaml" NetworkStackName="$P-network" AppSecurityGroupId="$APP_SG" CreateRds=true
DB_HOST=$(out "$P-data" DbEndpoint); DB_SECRET=$(out "$P-data" DbSecretArn)
echo "RDS endpoint: $DB_HOST"; echo "Secret: $DB_SECRET"
# The launch template changes -> rolling replacement of the instances, now with STORAGE=postgres
deploy "$P-app-ec2" "$INFRA/app-ec2.yaml" NetworkStackName="$P-network" StorageMode=postgres \
  DbHost="$DB_HOST" DbSecretArn="$DB_SECRET"
echo "Rolling update started. In ~5 min: curl $(out "$P-app-ec2" AppUrl)/api/info  -> storage: postgres"
