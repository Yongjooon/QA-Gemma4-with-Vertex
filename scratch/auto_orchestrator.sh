#!/usr/bin/env bash
# 3단계 자동 오케스트레이터.
#
# 동작:
#   - Stage 2 제출 → polling
#     · SUCCEEDED      → Stage 3 제출 후 동일 polling
#     · FAILED         → 사유 분석:
#                          preemption/transient면 동일 yaml 재제출 (auto-resume로 이어서)
#                          그 외는 중단 + 알림
#     · RUNNING/PENDING → 60초 후 재확인
#   - Stage 3 SUCCEEDED → 종료
#
# 어디서 실행하나?
#   - 옵션1: 사용자 컴퓨터 (켜져 있는 동안만)
#   - 옵션2: Cloud Shell (브라우저 탭 1개로 12시간/세션 무료)
#   - 옵션3: e2-micro VM 1대 ($0/month always-free tier)

set +e
BASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
if [ -f "$BASE_DIR/.env" ]; then
  set -a; source "$BASE_DIR/.env"; set +a
fi
PROJECT_NUM="${GCP_PROJECT_NUMBER:?GCP_PROJECT_NUMBER 미설정 (.env 확인)}"
REGION="${GCP_REGION:-us-central1}"
LOG="$BASE_DIR/scratch/orchestrator-$(date +%Y%m%d-%H%M%S).log"
MAX_RESUBMIT_PER_STAGE=5

log() { echo "$(date -u +%FT%TZ) $*" | tee -a "$LOG"; }

submit_job() {
  local yaml="$1" prefix="$2"
  local name
  name=$(gcloud ai custom-jobs create \
    --region="$REGION" \
    --display-name="${prefix}-$(date +%Y%m%d-%H%M%S)" \
    --config="$BASE_DIR/$yaml" \
    --format="value(name)" 2>&1 | tail -1)
  echo "$name"
}

# poll_job <job_name> → echoes final state ("SUCCEEDED" or "FAILED:<reason>")
poll_job() {
  local job="$1"
  while true; do
    local state
    state=$(gcloud ai custom-jobs describe "$job" --region="$REGION" --format="value(state)" 2>/dev/null)
    case "$state" in
      JOB_STATE_SUCCEEDED)
        echo "SUCCEEDED"
        return 0
        ;;
      JOB_STATE_FAILED|JOB_STATE_CANCELLED)
        local err
        err=$(gcloud ai custom-jobs describe "$job" --region="$REGION" --format="value(error.message)" 2>/dev/null)
        echo "FAILED:${err}"
        return 0
        ;;
      JOB_STATE_PENDING|JOB_STATE_QUEUED|JOB_STATE_RUNNING|"")
        sleep 60
        ;;
      *)
        log "  unknown state: $state"
        sleep 60
        ;;
    esac
  done
}

# returns 0 if the failure reason looks transient (preemption/quota/system) → resubmit
is_transient_failure() {
  local reason="$1"
  case "$reason" in
    *preempted*|*PREEMPT*|*RESOURCE_EXHAUSTED*|*QUOTA*|*temporarily*|*transient*|*INTERNAL*|*UNAVAILABLE*|*"non-zero status of 137"*|*OOMKilled*)
      return 0 ;;
    *)
      return 1 ;;
  esac
}

run_stage_with_resume() {
  local stage_name="$1" yaml="$2" prefix="$3"
  local attempt=1
  while [ "$attempt" -le "$MAX_RESUBMIT_PER_STAGE" ]; do
    log "[$stage_name] submit attempt $attempt"
    local job
    job=$(submit_job "$yaml" "$prefix")
    if [ -z "$job" ] || [[ "$job" != projects/* ]]; then
      log "[$stage_name] submit failed: $job"
      return 1
    fi
    log "[$stage_name] job=$job"

    local result
    result=$(poll_job "$job")
    case "$result" in
      SUCCEEDED)
        log "[$stage_name] ✓ SUCCEEDED"
        return 0
        ;;
      FAILED:*)
        local reason="${result#FAILED:}"
        log "[$stage_name] ✗ FAILED: $reason"
        if is_transient_failure "$reason"; then
          log "[$stage_name] transient failure → will resubmit (auto-resume)"
          attempt=$((attempt + 1))
          sleep 30
        else
          log "[$stage_name] non-transient failure → STOP"
          return 1
        fi
        ;;
    esac
  done
  log "[$stage_name] max resubmits ($MAX_RESUBMIT_PER_STAGE) reached → STOP"
  return 1
}

log "=========== AUTO ORCHESTRATOR START ==========="

if ! run_stage_with_resume "STAGE-2" "../vertex_jobs/vertex_stage2_job.yaml" "stage2-auto"; then
  log "Stage 2 failed terminally — Stage 3 not started"
  exit 1
fi

# Stage 2 SUCCEEDED → Stage 3 yaml uses initial_adapter_path pointing to stage2 final adapter.
# (stage3 yaml already configured to outputs/gemma4-stage2-v3/)
if ! run_stage_with_resume "STAGE-3" "../vertex_jobs/vertex_stage3_job.yaml" "stage3-auto"; then
  log "Stage 3 failed terminally"
  exit 1
fi

log "=========== ALL STAGES COMPLETE ==========="
