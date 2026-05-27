#!/usr/bin/env bash
# Track B (Gemma 4 E4B-it) 사전 검증 컨테이너 빌드 + GCR 푸시
# v3 §2.5 launch 전 1회 실행.
#
# 사용법:
#   export PROJECT_ID=<your-gcp-project>
#   bash v3/scripts/training/build_gemma4_validate_image.sh
#
# 필수 환경:
#   - docker daemon running
#   - gcloud auth configure-docker (1회) 완료
#   - $PROJECT_ID 에 대해 push 권한 보유
#
# 빌드 시간: ~5-10 분 (CUDA base 캐시 있으면 ~3분)
# 이미지 크기: ~12GB
set -euo pipefail

PROJECT_ID="${PROJECT_ID:?ENV PROJECT_ID required (e.g. export PROJECT_ID=my-gcp-project)}"
IMAGE_TAG="${IMAGE_TAG:-v3}"
IMAGE="gcr.io/${PROJECT_ID}/gemma4-validate:${IMAGE_TAG}"

# repo root 에서 실행되어야 함 (Dockerfile 의 COPY 경로가 repo root 기준)
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
cd "$REPO_ROOT"

if [[ ! -f "v3/scripts/training/Dockerfile.gemma4_validate" ]]; then
    echo "[ERROR] Dockerfile not found. Are you in the repo root?"
    echo "        pwd: $(pwd)"
    exit 1
fi
if [[ ! -f "v3/scripts/training/validate_gemma4.py" ]]; then
    echo "[ERROR] validate_gemma4.py not found."
    exit 1
fi

echo "[build] image: $IMAGE"
echo "[build] context: $(pwd)"

docker build \
    -f v3/scripts/training/Dockerfile.gemma4_validate \
    -t "$IMAGE" \
    .

echo "[push] pushing to $IMAGE ..."
docker push "$IMAGE"

echo ""
echo "[done] $IMAGE"
echo ""
echo "다음 단계:"
echo "  1. v3/scripts/training/gemma4_validate.yaml 의 PROJECT_ID_PLACEHOLDER 를 ${PROJECT_ID} 로 치환"
echo "  2. PROJECT_BUCKET_PLACEHOLDER 를 GCS bucket 명으로 치환 (보고서 저장 경로)"
echo "  3. HF_TOKEN 환경변수 추가 (Gemma 4 license 동의 후 발급된 토큰)"
echo "  4. gcloud ai custom-jobs create --region=us-central1 \\"
echo "         --display-name=v3-gemma4-validate-\$(date +%Y%m%d-%H%M) \\"
echo "         --config=v3/scripts/training/gemma4_validate.yaml"
