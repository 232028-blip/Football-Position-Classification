#!/bin/bash
# Read-only. Exits nonzero on denial, missing eligibility, or a non-Free plan.
set -euo pipefail
export AWS_PAGER=""
: "${AWS_REGION:?Set AWS_REGION to a permitted region}"
INSTANCE_TYPE=${INSTANCE_TYPE:-m7i-flex.large}
case "$INSTANCE_TYPE" in m7i-flex.large|c7i-flex.large) ;; *) echo "Select an approved x86 instance type." >&2; exit 1;; esac
plan=$(aws freetier get-account-plan-state --region us-east-1 --output json)
jq -e '.accountPlanType == "FREE" and .accountPlanStatus == "ACTIVE" and .accountPlanRemainingCredits.unit == "USD" and .accountPlanRemainingCredits.amount > 0' <<<"$plan" >/dev/null || { echo "Active Free account with remaining credit required. No provisioning." >&2; exit 1; }
type=$(aws ec2 describe-instance-types --region "$AWS_REGION" --filters "Name=instance-type,Values=$INSTANCE_TYPE" 'Name=free-tier-eligible,Values=true' --query 'InstanceTypes[0].InstanceType' --output text)
[[ "$type" == "$INSTANCE_TYPE" ]] || { echo "Instance type not verified eligible." >&2; exit 1; }
ami=$(aws ssm get-parameter --region "$AWS_REGION" --name /aws/service/canonical/ubuntu/server/24.04/stable/current/amd64/hvm/ebs-gp3/ami-id --query Parameter.Value --output text)
[[ "$ami" =~ ^ami-[0-9a-f]+$ ]]
eligible=$(aws ec2 describe-images --region "$AWS_REGION" --image-ids "$ami" --filters 'Name=free-tier-eligible,Values=true' 'Name=architecture,Values=x86_64' --query 'Images[0].ImageId' --output text)
[[ "$eligible" == "$ami" ]] || { echo "Ubuntu AMI not verified Free Tier eligible." >&2; exit 1; }
printf 'Free-plan eligibility checks passed. Verified AMI=%s INSTANCE_TYPE=%s REGION=%s\n' "$ami" "$INSTANCE_TYPE" "$AWS_REGION"
