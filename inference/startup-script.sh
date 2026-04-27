#!/usr/bin/env bash
# GCE VM startup script. 부팅 시 1회 실행 (이미 셋업되어 있으면 빠르게 통과).
# Deep Learning VM (Debian 12 + CUDA 12.x + Python 3.11) 베이스 가정.

set -e
exec > /var/log/startup-script.log 2>&1
echo "=== AutoQA inference VM startup $(date -u) ==="

INFER_DIR=/opt/inference
MODEL_DIR=$INFER_DIR/model
# GCS_MODEL_URI 와 GCS_CODE_PREFIX 는 이 스크립트가 startup-script로 전달될 때
# Vertex 메타데이터로 주입되거나, .env 에서 로드되어야 한다.
: "${GCS_MODEL_URI:?need GCS_MODEL_URI env var}"
: "${GCS_CODE_PREFIX:?need GCS_CODE_PREFIX env var}"
SERVICE_USER=$(getent passwd 1000 | cut -d: -f1 || echo root)

mkdir -p "$INFER_DIR" "$MODEL_DIR"
cd "$INFER_DIR"

# ── 1. server.py + requirements.txt 다운로드 (GCS에 미리 업로드해둠) ──
echo "[setup] 코드 다운로드: $GCS_CODE_PREFIX"
gcloud storage cp "$GCS_CODE_PREFIX/server.py" "$INFER_DIR/server.py"
gcloud storage cp "$GCS_CODE_PREFIX/requirements.txt" "$INFER_DIR/requirements.txt"

# ── 2. Python venv + deps ──
if [ ! -d "$INFER_DIR/venv" ]; then
  echo "[setup] venv 생성"
  python3 -m venv "$INFER_DIR/venv"
fi
source "$INFER_DIR/venv/bin/activate"
if [ ! -f "$INFER_DIR/.deps-installed" ]; then
  echo "[setup] pip 패키지 설치"
  pip install --upgrade pip
  if [ -f "$INFER_DIR/requirements.txt" ]; then
    pip install -r "$INFER_DIR/requirements.txt"
  else
    pip install torch transformers accelerate bitsandbytes sentencepiece fastapi uvicorn python-multipart psutil
  fi
  touch "$INFER_DIR/.deps-installed"
fi

# ── 3. 모델 다운로드 (15GB, 1회만) ──
if [ -z "$(ls -A $MODEL_DIR 2>/dev/null)" ]; then
  echo "[setup] 모델 다운로드: $GCS_MODEL_URI → $MODEL_DIR"
  gcloud storage cp -r "$GCS_MODEL_URI/*" "$MODEL_DIR/"
  echo "[setup] 모델 다운로드 완료"
else
  echo "[setup] 모델 이미 존재"
fi

# ── 4. systemd 서비스 등록 ──
cat > /etc/systemd/system/qa-inference.service <<'EOF'
[Unit]
Description=AutoQA Inference Server
After=network-online.target

[Service]
Type=simple
WorkingDirectory=/opt/inference
Environment=MODEL_DIR=/opt/inference/model
Environment=PORT=8001
Environment=MAX_NEW_TOKENS=4096
Environment=PYTHONUNBUFFERED=1
ExecStart=/opt/inference/venv/bin/python /opt/inference/server.py
Restart=on-failure
RestartSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable qa-inference.service
systemctl restart qa-inference.service
echo "[setup] qa-inference.service started"
echo "=== startup script done $(date -u) ==="
