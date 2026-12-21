#!/bin/bash
set -euo pipefail
export AWS_PAGER=""
: "${AWS_REGION:?Set AWS_REGION}"
plan=$(aws freetier get-account-plan-state --region us-east-1 --output json)
jq -e '.accountPlanType == "FREE" and .accountPlanStatus == "ACTIVE" and .accountPlanRemainingCredits.unit == "USD" and .accountPlanRemainingCredits.amount > 0' <<<"$plan" >/dev/null || { echo "An active Free account with credit is required." >&2; exit 1; }
export APP_ORIGIN
[[ "$GITHUB_SHA" =~ ^[a-f0-9]{40}$ ]]
[[ "$APP_ORIGIN" =~ ^https?://[A-Za-z0-9.-]+$ ]]
[[ "$GITHUB_REPOSITORY" =~ ^[a-zA-Z0-9_.-]+/[a-zA-Z0-9_.-]+$ ]]
script="set -eu
mkdir -p /opt/fifa
cd /opt/fifa
echo \"13389f463935d257e92811eebbd50405df1a982aa45233a63d1ce075daca133e  /opt/fifa-private-dataset/FIFA_Male_Players_2015_2023.csv\" | sha256sum -c -
git init -q
git fetch --depth=1 https://github.com/$GITHUB_REPOSITORY.git $GITHUB_SHA
git checkout --detach FETCH_HEAD
printf '%s\\n' 'APP_ORIGIN=$APP_ORIGIN' 'PORT=80' 'DATASET_DIR=/opt/fifa-private-dataset' > .env
bash ops/monitor-ec2.sh"
params=$(jq -n --arg script "$script" '{commands:[$script],executionTimeout:["3300"]}')
id=$(aws ssm send-command --document-name AWS-RunShellScript --instance-ids "$INSTANCE" --parameters "$params" --query Command.CommandId --output text)
for i in {1..240}; do
  sleep 15
  state=$(aws ssm get-command-invocation --instance-id "$INSTANCE" --command-id "$id" --query Status --output text)
  case "$state" in
    Success) break ;;
    Pending|InProgress|Delayed) continue ;;
    *) aws ssm get-command-invocation --instance-id "$INSTANCE" --command-id "$id"; exit 1 ;;
  esac
done
test "$state" = Success
aws ssm get-command-invocation --instance-id "$INSTANCE" --command-id "$id" --query StandardOutputContent --output text
curl -fsS -w 'HTTP %{http_code} in %{time_total}s\n' "$APP_ORIGIN/api/health"
python ops/e2e.py
