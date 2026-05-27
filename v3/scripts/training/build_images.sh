#!/usr/bin/env bash
# v3 Docker image build + push to Artifact Registry.
#
# Builds 3 images:
#   - qwen3-stage-a-v3:  Stage A SFT (NEFTune + packing + schema-mask)
#   - qwen3-dpo-v3:      Stage C DPO (DPOTrainer)
#   - qwen3-eval-v3:     vLLM 0.7.3 with guided_json support
#
# Prereqs:
#   - gcloud auth configure-docker us-central1-docker.pkg.dev
#   - Artifact Registry repo 'gemma-training' exists in us-central1
#
# Usage:
#   bash v3/scripts/training/build_images.sh [stage-a|dpo|eval|all]

set -euo pipefail

PROJECT="YOUR_GCP_PROJECT_ID"
REGION="us-central1"
REPO="gemma-training"
REGISTRY="${REGION}-docker.pkg.dev/${PROJECT}/${REPO}"

TARGET="${1:-all}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/../../.." && pwd)"

build_and_push() {
    local name="$1"
    local dockerfile="$2"
    local tag="${REGISTRY}/${name}:latest"
    echo ""
    echo "==== Building ${name} ===="
    cd "${REPO_ROOT}"
    docker build -t "${tag}" -f "${dockerfile}" .
    echo "==== Pushing ${name} ===="
    docker push "${tag}"
}

case "${TARGET}" in
    stage-a|all)
        build_and_push "qwen3-stage-a-v3" "v3/scripts/training/Dockerfile.qwen3"
        ;;
esac

case "${TARGET}" in
    dpo|all)
        build_and_push "qwen3-dpo-v3" "v3/scripts/training/Dockerfile.qwen3"
        # DPO uses same Dockerfile; entrypoint switched via args
        ;;
esac

case "${TARGET}" in
    eval|all)
        # Eval image will be created separately (vLLM 0.7.3)
        echo "Skip eval image build (separate Dockerfile.qwen3_eval needed)"
        ;;
esac

echo ""
echo "==== Done. Images pushed to ${REGISTRY}/* ===="
