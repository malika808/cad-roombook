#!/usr/bin/env bash
# Practice 4 evidence: Multi-AZ on, private, SG-to-SG rule, app talks to RDS.
source "$(dirname "$0")/common.sh"
DB_ID=$(aws rds describe-db-instances --query "DBInstances[?TagList[?Key=='aws:cloudformation:stack-name' && Value=='$P-data']].DBInstanceIdentifier | [0]" --output text)
aws rds describe-db-instances --db-instance-identifier "$DB_ID" --query 'DBInstances[0].{Engine:Engine,Version:EngineVersion,MultiAZ:MultiAZ,AZ:AvailabilityZone,Standby:SecondaryAvailabilityZone,Public:PubliclyAccessible,Encrypted:StorageEncrypted,Backups:BackupRetentionPeriod,SubnetGroup:DBSubnetGroup.DBSubnetGroupName,Secret:MasterUserSecret.SecretArn}' --output table
SG=$(aws rds describe-db-instances --db-instance-identifier "$DB_ID" --query 'DBInstances[0].VpcSecurityGroups[0].VpcSecurityGroupId' --output text)
echo "== DB security group inbound rule (source is a security group, not an IP range)"
aws ec2 describe-security-groups --group-ids "$SG" --query 'SecurityGroups[0].IpPermissions' --output json
URL=$(out "$P-app-ec2" AppUrl)
TOMORROW=$(date -u -d tomorrow +%F)
echo "== app on RDS"
curl -s "$URL/api/info"; echo
curl -s -X POST "$URL/api/bookings" -H 'Content-Type: application/json' \
  -d "{\"roomId\":\"LIB-102\",\"slot\":\"${TOMORROW}T15\",\"userId\":\"malika@kbtu.kz\"}"; echo
for i in 1 2 3 4; do curl -s "$URL/api/bookings?room=LIB-102&date=$TOMORROW"; echo; done
echo "(every instance sees the same booking now - the state left the instances)"
