# v3 명령어 cheatsheet (한 페이지)

> 모든 명령은 repo root `c:/Users/SSAFY/Documents/A101 테스트/vertex_Gemma4` 기준.

## 데이터 준비 (one-time)

```powershell
# T1 cleansing
python v3/scripts/v3_cleanse_min.py

# T2 input compression
python v3/scripts/v3_compact_inputs.py

# T5 DPO negatives (audit 기반 7.7K pairs)
python v3/scripts/v3_synthesize_dpo_negatives.py

# T4 teacher prompts 생성 (76 calls)
python v3/scripts/v3_call_teacher.py prepare-prompts
```

## Codex teacher batch

```powershell
# 1회 smoke test
powershell -ExecutionPolicy Bypass -File v3/scripts/run_codex_batch.ps1 -Limit 1

# 본 batch
powershell -ExecutionPolicy Bypass -File v3/scripts/run_codex_batch.ps1 -TimeoutSec 1200

# Dry-run
powershell -ExecutionPolicy Bypass -File v3/scripts/run_codex_batch.ps1 -DryRun

# 특정 사이트만 (재시도용)
powershell -ExecutionPolicy Bypass -File v3/scripts/run_codex_batch.ps1 -Site naver
```

### Codex tips
- `~/.codex/config.toml` 에 `model_reasoning_effort = "low"` 적용 확인
- Stale tmp 정리: `Remove-Item "$env:USERPROFILE\.codex\tmp\arg0\*" -Recurse -Force`
- 평균 호출 시간 **15.6분** (smoke 13.9 / content 15.5 / form 15.9 / balanced 19.5)
- 평균 output **129KB / 100 scenarios**

## Codex 완료 후 자동 orchestration

```powershell
# 1줄로 collect + SFT 빌드 + GCS 업로드
.\v3\scripts\run_post_codex.ps1

# 옵션:
.\v3\scripts\run_post_codex.ps1 -DryRun          # 실행 안 함, 계획만
.\v3\scripts\run_post_codex.ps1 -SkipUpload      # GCS 업로드 skip
```

## 수동 단계

```powershell
# 응답 검증
python v3/scripts/v3_call_teacher.py collect-responses

# SFT JSONL 빌드 (clean only)
python v3/scripts/v3_build_sft_jsonl.py

# SFT JSONL 빌드 (clean + teacher)
python v3/scripts/v3_build_sft_jsonl.py --include-teacher

# GCS 업로드
gsutil -m cp v3/data/sft/*.jsonl gs://YOUR_GCS_BUCKET/v3/sft/
gsutil -m cp v3/data/dpo/pre_dpo_pairs.jsonl gs://YOUR_GCS_BUCKET/v3/dpo/
```

## Vertex training

```powershell
# HP sweep (4 trial 동시)
python v3/scripts/v3_hp_sweep_launch.py

# HP sweep 완료 후 best config 선정
python v3/scripts/v3_hp_sweep_select.py

# Stage A SFT launch (HP sweep best config 적용 후)
gcloud ai custom-jobs create `
  --region=us-central1 `
  --display-name=v3-qwen3-stage-a-v1 `
  --config=v3/scripts/training/vertex_qwen3_stage_a.yaml

# Auto-requeue wrapper (preemption 안전)
python v3/scripts/training/submit_with_auto_requeue.py `
  --config v3/scripts/training/vertex_qwen3_stage_a.yaml `
  --display-name-prefix v3-qwen3-stage-a `
  --region us-central1 `
  --output-gs-prefix gs://YOUR_GCS_BUCKET/v3/outputs/qwen3-stage-a-v1 `
  --target-epochs 2 --max-attempts 8

# Stage C DPO (always-run, Stage A 완료 후)
# yaml 의 --stage_a_adapter 를 Stage A best checkpoint 로 갱신 후 실행
gcloud ai custom-jobs create `
  --region=us-central1 `
  --display-name=v3-qwen3-stage-c-dpo `
  --config=v3/scripts/training/vertex_qwen3_stage_c_dpo.yaml
```

## 평가 + 배포

```powershell
# Stage A 평가 (guided_json off — 학습 자체 능력)
python v3/scripts/v3_eval_runner.py `
  --model gs://YOUR_GCS_BUCKET/v3/outputs/qwen3-stage-a-v1/best `
  --test-jsonl v3/data/sft/qwen3-stage-a-v1-test.jsonl `
  --output v3/eval/qwen3-stage-a-v1-eval.json

# Stage D 평가 (guided_json on — production)
python v3/scripts/v3_eval_runner.py `
  --model v3/outputs/qwen3-final-fp8 `
  --test-jsonl v3/data/sft/qwen3-stage-a-v1-test.jsonl `
  --output v3/eval/qwen3-final-eval.json `
  --guided

# Stage D 배포 (merge + FP8 + serve)
python v3/scripts/v3_stage_d_deploy.py `
  --stage-a-adapter gs://.../v3/outputs/qwen3-stage-a-v1/best `
  --stage-c-adapter gs://.../v3/outputs/qwen3-stage-c-dpo/best `
  --output-dir v3/outputs/qwen3-final

# Serve only
python v3/scripts/v3_stage_d_deploy.py --serve-only --model v3/outputs/qwen3-final-fp8

# Smoke test against running endpoint
python v3/scripts/v3_stage_d_deploy.py --smoke-only --endpoint http://localhost:8000
```

## Docker

```powershell
# 빌드 + push (provenance=false 권장 — BuildKit attestation 우회)
docker buildx build --provenance=false --sbom=false --platform=linux/amd64 `
  --tag us-central1-docker.pkg.dev/YOUR_GCP_PROJECT_ID/gemma-training/qwen3-stage-a-v3:latest `
  -f v3/scripts/training/Dockerfile.qwen3 --output type=registry .

# 등록 확인
gcloud artifacts docker images list us-central1-docker.pkg.dev/YOUR_GCP_PROJECT_ID/gemma-training
```

## 진행 상황 점검

```powershell
# Codex batch 진행
ls v3/data_teacher_responses/*/*.raw.txt | Measure-Object | Select-Object Count
tail -20 v3/scripts/_codex_batch.log

# 누락 사이트 우선순위 (codex 토큰 회복 후 재시도용)
cat v3/data_teacher_prompts/_missing_priority.tsv

# 학습 data 통계
python v3/scripts/v3_build_sft_jsonl.py 2>&1 | tail -30
```

## 트러블슈팅

| 증상 | 원인 | 해결 |
|---|---|---|
| codex batch 모두 fail (4초 안) | stale `~/.codex/tmp/arg0/` | `Remove-Item ~/.codex/tmp/arg0/* -Recurse -Force` |
| codex 403 Forbidden | ChatGPT 토큰/세션 한도 | 5-24h 대기 후 재시도 (resumable) |
| docker push manifest stall | BuildKit attestation | `--provenance=false --sbom=false` 로 재빌드 |
| Build context > 1GB | `.dockerignore` 미작동 | `v3/data*`, `v2/data/`, `v2/outputs/` 제외 |
| Vertex job fail "unknown flag" | yaml ↔ argparse 불일치 | `python train_qwen3_qlora.py --help` 로 확인 |

## 최종 합격선 (Stage D)

| # | 지표 | 목표 |
|---|---|---|
| 1 | validator pass rate (test 19 사이트) | ≥ 92% |
| 5 | nodeId hallucination rate | ≤ 3% |
| 8 | contract violation rate | ≤ 1% |
| 9 | avoid_auto_generation 생성률 | ≤ 0.5% |

→ 예상 결과: **validator pass 95-97%**
