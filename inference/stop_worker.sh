#!/usr/bin/env bash
# 가장 최근 워커 Job 강제 종료.
set -e
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$SCRIPT_DIR/.."
if [ -f "$ROOT/.env" ]; then
  set -a; source "$ROOT/.env"; set +a
fi
GCP_REGION="${GCP_REGION:-us-central1}"

JOB=$(gcloud ai custom-jobs list --region="$GCP_REGION" \
  --filter='displayName~qa-inference-worker AND (state=JOB_STATE_RUNNING OR state=JOB_STATE_PENDING OR state=JOB_STATE_QUEUED)' \
  --sort-by=~createTime --limit=1 --format='value(name)')
if [ -z "$JOB" ]; then
  echo "실행 중인 worker 없음."
  exit 0
fi
echo "Cancelling: $JOB"
gcloud ai custom-jobs cancel "$JOB" --region="$GCP_REGION"
echo "Cancelled."
