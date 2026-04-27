#!/usr/bin/env bash
# Stage 2 → Stage 3 자동 와처. e2-micro VM에서 nohup 백그라운드 실행 가정.
#
# 동작:
#   1) Stage 2 제출 → 60초 간격 polling
#      - SUCCEEDED → Stage 3 단계로 진행
#      - PREEMPTION 신호 → 30초 후 재제출 (auto-resume from last checkpoint)
#      - OOM / 그 외 모든 에러 → 즉시 정지 + 사용자 조치 대기
#   2) Stage 3 제출 → 동일 polling/판정 규칙
#      - SUCCEEDED → 와처 종료 (전체 파이프라인 완료)
#      - PREEMPTION → 재제출
#      - OOM / 그 외 → 즉시 정지
#   * 단계당 preemption 재제출 최대 10회
#   * 모든 이벤트(제출/상태변화/실패사유/재제출/종료) 로그
#
# 로그: /home/$USER/stage23_watcher.log
# 사전 업로드 필요 (VM 홈디렉토리): vertex_stage2_job.yaml, vertex_stage3_job.yaml

set +e
REGION=us-central1
HOME_DIR="/home/$(whoami)"
LOG="$HOME_DIR/stage23_watcher.log"
MAX_RESUBMIT=10

log() { echo "$(date -u +%FT%TZ) $*" | tee -a "$LOG"; }

# Preemption 전용 (FLEX_START 강제 회수)
is_preemption() {
  local r="$1"
  case "$r" in
    *preempted*|*Preempted*|*PREEMPTED*|*"preemption"*|*"was preempted"*)
      return 0 ;;
    *) return 1 ;;
  esac
}

# OOM 명시 감지 (로그 명확화)
is_oom() {
  local r="$1"
  case "$r" in
    *OutOfMemoryError*|*"out of memory"*|*OOMKilled*|*"non-zero status of 137"*|*CUDA_ERROR_OUT_OF_MEMORY*)
      return 0 ;;
    *) return 1 ;;
  esac
}

submit() {
  local yaml="$1" prefix="$2"
  gcloud ai custom-jobs create \
    --region="$REGION" \
    --display-name="${prefix}-$(date +%Y%m%d-%H%M%S)" \
    --config="$yaml" \
    --format="value(name)" 2>&1 | tail -1
}

poll() {
  local job="$1"
  while true; do
    local state
    state=$(gcloud ai custom-jobs describe "$job" --region="$REGION" --format="value(state)" 2>/dev/null)
    case "$state" in
      JOB_STATE_SUCCEEDED)
        echo "SUCCEEDED"; return 0 ;;
      JOB_STATE_FAILED|JOB_STATE_CANCELLED)
        local err
        err=$(gcloud ai custom-jobs describe "$job" --region="$REGION" --format="value(error.message)" 2>/dev/null)
        echo "FAILED:${err}"; return 0 ;;
      JOB_STATE_PENDING|JOB_STATE_QUEUED|JOB_STATE_RUNNING|"")
        sleep 60 ;;
      *)
        log "  unknown state: $state"; sleep 60 ;;
    esac
  done
}

# run_stage <stage_name> <yaml_basename> <display_prefix>
# returns 0 on SUCCEEDED, exits process on terminal failure
run_stage() {
  local name="$1" yaml_base="$2" prefix="$3"
  local yaml="$HOME_DIR/$yaml_base"
  if [ ! -f "$yaml" ]; then
    log "[$name] CONFIG NOT FOUND: $yaml — STOP"
    exit 3
  fi
  local attempt=1
  while [ "$attempt" -le "$MAX_RESUBMIT" ]; do
    log "[$name] submit attempt $attempt (yaml=$yaml_base)"
    local job
    job=$(submit "$yaml" "$prefix")
    if [[ "$job" != projects/* ]]; then
      log "[$name] submit FAILED (gcloud error): $job"
      sleep 30
      attempt=$((attempt + 1))
      continue
    fi
    log "[$name] job=$job"

    local result
    result=$(poll "$job")
    case "$result" in
      SUCCEEDED)
        log "[$name] ✓ SUCCEEDED"
        return 0 ;;
      FAILED:*)
        local reason="${result#FAILED:}"
        log "[$name] ✗ FAILED: $reason"
        if is_preemption "$reason"; then
          log "[$name] PREEMPTION 감지 → 30초 후 재제출 (auto-resume from last checkpoint)"
          attempt=$((attempt + 1))
          sleep 30
        elif is_oom "$reason"; then
          log "[$name] OOM 감지 → STOP. 사용자 조치 대기 (yaml의 CPU_OFFLOAD_GPU_MEM_GIB 낮추거나 max_seq_length 축소 검토)"
          exit 2
        else
          log "[$name] 비-preemption 에러 → STOP. 사용자 조치 대기 (Cloud Logging에서 traceback 확인 필요)"
          exit 1
        fi ;;
    esac
  done
  log "[$name] preemption 재제출 한도($MAX_RESUBMIT) 도달 → STOP"
  exit 4
}

log "=========== STAGE 2 → 3 WATCHER START ==========="
log "home=$HOME_DIR  region=$REGION  max_resubmit=$MAX_RESUBMIT"

run_stage "STAGE-2" "vertex_stage2_job.yaml" "stage2-watcher"
log "Stage 2 완료. 30초 대기 후 Stage 3 시작."
sleep 30
run_stage "STAGE-3" "vertex_stage3_job.yaml" "stage3-watcher"

log "=========== ALL STAGES COMPLETE ==========="
exit 0
