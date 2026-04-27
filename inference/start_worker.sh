#!/usr/bin/env bash
# Vertex Custom Job 워커 시작.
# 한 번만 실행하면 됨. 30분 idle 시 자동 종료, 다시 필요하면 또 실행.
set -e
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$SCRIPT_DIR/.."

# .env 로드
if [ -f "$ROOT/.env" ]; then
  set -a; source "$ROOT/.env"; set +a
fi
BUCKET="${GCS_BUCKET:-${BUCKET:-}}"
GCP_REGION="${GCP_REGION:-us-central1}"
if [ -z "$BUCKET" ]; then
  echo "ERROR: .env 의 GCS_BUCKET 또는 BUCKET 미설정" >&2
  exit 1
fi

echo "[1/2] worker.py 를 GCS에 업로드..."
gcloud storage cp "$SCRIPT_DIR/worker.py" "gs://$BUCKET/inference/worker.py"

# 큐 prefix 미리 생성 (gcloud storage는 빈 prefix 자동 생성하지만 명시)
echo "[2/2] Vertex Custom Job 제출..."
JOB_NAME="qa-inference-worker-$(date +%Y%m%d-%H%M%S)"
JOB_FULL=$(gcloud ai custom-jobs create \
  --region="$GCP_REGION" \
  --display-name="$JOB_NAME" \
  --config="$SCRIPT_DIR/../vertex_jobs/vertex_worker_job.yaml" \
  --format="value(name)" 2>&1 | tail -1)

echo ""
echo "▶ Job submitted: $JOB_FULL"
echo "  - 큐 대기 시간 (FLEX_START): 0~30분 변동"
echo "  - 큐 통과 후 모델 다운로드+로드: ~5-10분"
echo "  - 그 후 큐의 추론 요청을 빠르게 처리"
echo ""
echo "▶ 상태 확인:"
echo "  gcloud ai custom-jobs describe $JOB_FULL --region=us-central1 --format='value(state)'"
echo ""
echo "▶ 로그:"
echo "  gcloud logging read 'resource.labels.job_id=\"$(basename $JOB_FULL)\"' --limit=20 --order=desc"
echo ""
echo "▶ 강제 종료 (idle timeout 기다리기 싫을 때):"
echo "  gcloud ai custom-jobs cancel $JOB_FULL --region=us-central1"
