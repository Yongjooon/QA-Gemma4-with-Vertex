# Stage 2 학습 데이터를 GCS 에 업로드.
# 실행 전: gcloud auth application-default login (또는 gcloud auth login) 완료 필요.

$Bucket = "<YOUR_BUCKET>"
$Prefix = "qa-stage2"

$ScratchDir = "c:\Users\SSAFY\Documents\A101 테스트\vertex_Gemma4\scratch"

Write-Host "→ uploading qa-sft-train.jsonl"
gcloud storage cp "$ScratchDir\qa-sft-train.jsonl" "gs://$Bucket/$Prefix/train.jsonl"

Write-Host "→ uploading qa-sft-val.jsonl"
gcloud storage cp "$ScratchDir\qa-sft-val.jsonl" "gs://$Bucket/$Prefix/valid.jsonl"

Write-Host "→ uploading with-meta variants (debug)"
gcloud storage cp "$ScratchDir\qa-sft-train.with-meta.jsonl" "gs://$Bucket/$Prefix/train.with-meta.jsonl"
gcloud storage cp "$ScratchDir\qa-sft-val.with-meta.jsonl"   "gs://$Bucket/$Prefix/valid.with-meta.jsonl"

Write-Host "✓ done. yaml 안의 train_file/validation_file 경로와 일치해야 함:"
Write-Host "  gs://$Bucket/$Prefix/train.jsonl"
Write-Host "  gs://$Bucket/$Prefix/valid.jsonl"
