#!/usr/bin/env bash
# 전체 오케스트레이터: build wait → 양쪽 region submit → loser cancel → training wait → 다운로드
# 모든 결정/상태/에러를 orchestrator.log에 기록.

set +e
BASE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LOG="$BASE/scratch/orchestrator.log"

# .env 로드
if [ -f "$BASE/.env" ]; then
  set -a; source "$BASE/.env"; set +a
fi
PROJECT_NUM="${GCP_PROJECT_NUMBER:?GCP_PROJECT_NUMBER 미설정 (.env 확인)}"
BUCKET="${GCS_BUCKET:?GCS_BUCKET 미설정 (.env 확인)}"

log() { echo "$(date -u +%FT%TZ) $*" | tee -a "$LOG"; }

log "=========== ORCHESTRATOR START ==========="

# Step 1: 가장 최신 build가 SUCCESS 될 때까지 대기 (max 30분)
log "Step 1: waiting for latest Cloud Build to finish"
DEADLINE=$(( $(date +%s) + 1800 ))
while true; do
  BID=$(gcloud builds list --limit=1 --format="value(id)" 2>/dev/null)
  STATUS=$(gcloud builds describe "$BID" --format="value(status)" 2>/dev/null)
  log "  build $BID : $STATUS"
  case "$STATUS" in
    SUCCESS) log "  ✓ build success"; break ;;
    FAILURE|TIMEOUT|CANCELLED|INTERNAL_ERROR|EXPIRED) log "  ✗ build failed: $STATUS"; exit 1 ;;
  esac
  if [ $(date +%s) -gt $DEADLINE ]; then log "  ✗ build timeout (30min)"; exit 1; fi
  sleep 30
done

# Step 2: 양쪽 region 동시 submit
TS=$(date +%Y%m%d-%H%M%S)
log "Step 2: submit both regions  ts=$TS"
US_JOB=$(gcloud ai custom-jobs create --region=us-central1 \
  --display-name="auto-uc1-$TS" \
  --config="$BASE/vertex_jobs/vertex_qa_stage2_job.yaml" \
  --format="value(name)" 2>>"$LOG")
log "  US: $US_JOB"
EU_JOB=$(gcloud ai custom-jobs create --region=europe-west4 \
  --display-name="auto-eu-$TS" \
  --config="$BASE/vertex_jobs/vertex_qa_stage2_job_euw4.yaml" \
  --format="value(name)" 2>>"$LOG")
log "  EU: $EU_JOB"
if [ -z "$US_JOB" ] && [ -z "$EU_JOB" ]; then log "  ✗ both submit failed"; exit 2; fi

# Step 3: 한 쪽이 RUNNING 진입할 때까지 polling (max 4시간)
log "Step 3: wait for one region to enter RUNNING"
WINNER=""; WINNER_REGION=""; LOSER=""; LOSER_REGION=""
WAIT_DEADLINE=$(( $(date +%s) + 14400 ))
while true; do
  US_S=$(gcloud ai custom-jobs describe "$US_JOB" --format="value(state)" 2>/dev/null)
  EU_S=$(gcloud ai custom-jobs describe "$EU_JOB" --region=europe-west4 --format="value(state)" 2>/dev/null)
  log "  US:$US_S EU:$EU_S"
  if [ "$US_S" = "JOB_STATE_RUNNING" ] || [ "$US_S" = "JOB_STATE_SUCCEEDED" ]; then
    WINNER=$US_JOB; WINNER_REGION=us-central1; LOSER=$EU_JOB; LOSER_REGION=europe-west4; break
  fi
  if [ "$EU_S" = "JOB_STATE_RUNNING" ] || [ "$EU_S" = "JOB_STATE_SUCCEEDED" ]; then
    WINNER=$EU_JOB; WINNER_REGION=europe-west4; LOSER=$US_JOB; LOSER_REGION=us-central1; break
  fi
  US_DEAD=0; EU_DEAD=0
  case "$US_S" in JOB_STATE_FAILED|JOB_STATE_CANCELLED|JOB_STATE_EXPIRED) US_DEAD=1 ;; esac
  case "$EU_S" in JOB_STATE_FAILED|JOB_STATE_CANCELLED|JOB_STATE_EXPIRED) EU_DEAD=1 ;; esac
  if [ "$US_DEAD$EU_DEAD" = "11" ]; then log "  ✗ both terminal failed before RUNNING"; exit 3; fi
  if [ $(date +%s) -gt $WAIT_DEADLINE ]; then log "  ✗ RUNNING wait timeout (4h)"; exit 3; fi
  sleep 60
done
log "  ✓ WINNER: $WINNER ($WINNER_REGION)"
log "  → cancel LOSER: $LOSER ($LOSER_REGION)"
gcloud ai custom-jobs cancel "$LOSER" --region=$LOSER_REGION --quiet 2>>"$LOG" | tee -a "$LOG"

# Step 4: 학습 완료까지 대기 (max 12시간)
log "Step 4: wait for training to finish (job=$WINNER)"
TRAIN_DEADLINE=$(( $(date +%s) + 43200 ))
while true; do
  S=$(gcloud ai custom-jobs describe "$WINNER" --region=$WINNER_REGION --format="value(state)" 2>/dev/null)
  log "  state=$S"
  case "$S" in
    JOB_STATE_SUCCEEDED) log "  ✓ TRAINING SUCCEEDED"; break ;;
    JOB_STATE_FAILED|JOB_STATE_CANCELLED|JOB_STATE_EXPIRED)
      log "  ✗ TRAINING $S"
      gcloud logging read "resource.type=\"ml_job\" AND resource.labels.job_id=\"${WINNER##*/}\"" --limit=30 --format="value(textPayload)" --order=desc 2>/dev/null | head -100 >> "$LOG"
      exit 4 ;;
  esac
  if [ $(date +%s) -gt $TRAIN_DEADLINE ]; then log "  ✗ training timeout (12h)"; exit 4; fi
  sleep 120
done

# Step 5: 어댑터 로컬 다운로드
log "Step 5: download adapter to local"
LOCAL_DIR="$BASE/outputs/gemma4-qa-stage2-final"
mkdir -p "$LOCAL_DIR"
gcloud storage cp -r "gs://$BUCKET/outputs/gemma4-qa-stage2-v2/*" "$LOCAL_DIR/" 2>>"$LOG" | tee -a "$LOG"
log "  ✓ downloaded to $LOCAL_DIR"

log "=========== ORCHESTRATOR DONE ==========="
exit 0
