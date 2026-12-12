#!/usr/bin/env bash
# Practice 2 evidence: terminate one instance by hand and watch the ASG replace it.
source "$(dirname "$0")/common.sh"
ASG=$(out roombook-p2-ec2 AutoScalingGroupName)
show() { aws autoscaling describe-auto-scaling-groups --auto-scaling-group-names "$ASG" \
  --query 'AutoScalingGroups[0].Instances[].[InstanceId,AvailabilityZone,LifecycleState,HealthStatus]' --output table; }
echo "== before"; show
VICTIM=$(aws autoscaling describe-auto-scaling-groups --auto-scaling-group-names "$ASG" \
  --query 'AutoScalingGroups[0].Instances[0].InstanceId' --output text)
echo "== terminating $VICTIM"
aws ec2 terminate-instances --instance-ids "$VICTIM" --query 'TerminatingInstances[0].CurrentState.Name' --output text
for i in $(seq 1 20); do sleep 30; echo "== after $((i*30)) s"; show
  N=$(aws autoscaling describe-auto-scaling-groups --auto-scaling-group-names "$ASG" \
      --query "length(AutoScalingGroups[0].Instances[?LifecycleState=='InService'])" --output text)
  [ "$N" -ge 2 ] && ! aws autoscaling describe-auto-scaling-groups --auto-scaling-group-names "$ASG" \
      --query 'AutoScalingGroups[0].Instances[].InstanceId' --output text | grep -q "$VICTIM" && break
done
echo "== scaling activities (screenshot this)"
aws autoscaling describe-scaling-activities --auto-scaling-group-name "$ASG" --max-items 3 \
  --query 'Activities[].[StartTime,StatusCode,Description]' --output table
