# Track B (Gemma 4 E4B-it) 사전 검증 — 실행 가이드

> 본 문서: [`v3학습계획_확정.md`](../../docs/v3학습계획_확정.md) §2.5 의 launch 절차.
> 목적: 본 학습 ($30, ~8h) 직전 R3-type 함정을 $5 / 30분 안에 미리 발견.

---

## 0. 사전 준비 (1회만, ~30분)

### 0.1 Hugging Face 에서 Gemma 4 license 동의

1. https://huggingface.co/google/gemma-4-E4B-it 접속
2. 로그인 → "Acknowledge license" 클릭
3. Profile → Access Tokens → Read 권한 token 발급 (`hf_xxx`)

### 0.2 GCP 환경 변수

```powershell
# PowerShell
$env:PROJECT_ID = "your-gcp-project-id"
$env:HF_TOKEN   = "hf_xxx"  # 위에서 발급한 토큰
```
```bash
# Bash
export PROJECT_ID=your-gcp-project-id
export HF_TOKEN=hf_xxx
```

### 0.3 GCP CLI 인증

```bash
gcloud auth login
gcloud config set project $PROJECT_ID
gcloud auth configure-docker     # docker push to gcr.io
```

### 0.4 quota 확인

```bash
gcloud compute regions describe us-central1 \
    --format="value(quotas)" | grep -i a100
```
A100 FLEX_START quota ≥ 1 이어야 함. 없으면 quota 증가 신청 (수 시간 ~ 1일).

---

## 1. 컨테이너 빌드 + 푸시 (~5–10분)

```bash
bash v3/scripts/training/build_gemma4_validate_image.sh
```

성공 시 출력: `[done] gcr.io/$PROJECT_ID/gemma4-validate:v3`.

---

## 2. yaml 치환

`v3/scripts/training/gemma4_validate.yaml` 의 3개 placeholder 를 실제 값으로 치환:

| placeholder | 값 |
|---|---|
| `PROJECT_ID_PLACEHOLDER` | `$PROJECT_ID` |
| `PROJECT_BUCKET_PLACEHOLDER` | 결과 저장 GCS bucket (예: `YOUR_GCS_BUCKET`) |

PowerShell:
```powershell
(Get-Content v3\scripts\training\gemma4_validate.yaml) `
    -replace 'PROJECT_ID_PLACEHOLDER', $env:PROJECT_ID `
    -replace 'PROJECT_BUCKET_PLACEHOLDER', 'YOUR_GCS_BUCKET' `
    | Set-Content v3\scripts\training\gemma4_validate.yaml
```

Bash:
```bash
sed -i "s|PROJECT_ID_PLACEHOLDER|$PROJECT_ID|g; s|PROJECT_BUCKET_PLACEHOLDER|YOUR_GCS_BUCKET|g" \
    v3/scripts/training/gemma4_validate.yaml
```

### 2.1 HF_TOKEN 주입

yaml 의 주석처리된 `HF_TOKEN` env 부분 활성화. 보안상 직접 값 입력보다 Vertex Secret Manager 사용 권장:

```yaml
        - name: HF_TOKEN
          value: $HF_TOKEN
```

또는 Secret Manager 참조 (권장):
```yaml
        - name: HF_TOKEN
          valueFrom:
            secretKeyRef:
              name: projects/$PROJECT_NUMBER/secrets/hf-token-gemma4/versions/latest
```

---

## 3. Vertex Custom Job launch (~25분)

```bash
gcloud ai custom-jobs create \
    --region=us-central1 \
    --display-name=v3-gemma4-validate-$(date +%Y%m%d-%H%M) \
    --config=v3/scripts/training/gemma4_validate.yaml
```

출력:
```
Custom Job [projects/.../customJobs/123456789] created.
```

### 3.1 진행 모니터링

```bash
# job ID 확인
gcloud ai custom-jobs list --region=us-central1 --limit=5

# 로그 stream
gcloud ai custom-jobs stream-logs <JOB_ID> --region=us-central1

# 또는 Vertex AI Console:
# https://console.cloud.google.com/vertex-ai/training/custom-jobs?project=$PROJECT_ID
```

---

## 4. 결과 해석 (~2분)

### 4.1 결과 download

```bash
gsutil cp gs://<bucket>/v3/validate/gemma4-validate-report.json ./
cat gemma4-validate-report.json | python -m json.tool
```

### 4.2 `decision` 필드 기준 의사결정

| `decision` | 의미 | 다음 단계 |
|---|---|---|
| `PROCEED_DATA_INDEPENDENT` | step 1–5 모두 pass (skip-smoke 모드) | 데이터 마무리 후 step 6–7 실행 (§5 참조) |
| `PROCEED` | step 1–7 모두 pass | Track B 본 학습 진행 OK |
| `ABORT_TRACK_B` | step 1–5 중 하나라도 fail | **Track B 폐기 → Track A 단독 진행** (Qwen3-14B fallback 없음, §2.5 step 8) |

### 4.3 step 별 결과 표 (예시)

```json
{
  "summary": { "pass": 5, "fail": 0, "skip": 2, "data_independent_pass": true },
  "decision": "PROCEED_DATA_INDEPENDENT",
  "steps": [
    { "step": 1, "name": "bf16 load",               "status": "pass", "duration_sec": 65.2 },
    { "step": 2, "name": "QLoRA NF4 forward",       "status": "pass", "duration_sec": 95.7 },
    { "step": 3, "name": "flash_attention_2",       "status": "pass",
      "diagnostics": { "recommended_attn": "flash_attention_2", "fallback_needed": false } },
    { "step": 4, "name": "tokenizer config",        "status": "pass",
      "diagnostics": { "padding_side": "left", "korean_chars_per_token": 1.42 } },
    { "step": 5, "name": "chat template round-trip","status": "pass",
      "diagnostics": { "gemma_markers_found": ["<start_of_turn>", "<end_of_turn>"], "thinking_mode_supported": true } },
    { "step": 6, "name": "smoke train",             "status": "skip" },
    { "step": 7, "name": "post-train inference",    "status": "skip" }
  ]
}
```

### 4.4 주요 실패 시나리오 + 대응

| step 실패 | 원인 가능성 | 대응 |
|---|---|---|
| step 1 OOM / load 실패 | bf16 + A100 40GB 부족 — Gemma 4 가 예상보다 큼 | Track B 폐기 |
| step 2 NF4 OOM | bitsandbytes 와 Gemma 4 미호환 | bnb 버전 변경 시도, 안 되면 폐기 |
| step 3 flash_attn fail | flash-attn 2.6.3 가 Gemma 4 architecture 미지원 | `--attn_implementation=sdpa` 사용 — 학습 속도 약간 ↓ but 진행 가능 |
| step 4 tokenizer 한국어 비효율 (chars/token < 0.8) | Gemma 4 의 한국어 토큰 부족 | warning 만 — 진행 가능. max_seq_length 증가 또는 한국어 사이트 비중 ↓ 고려 |
| step 5 chat template 실패 | tokenizer 의 chat_template 정의 누락 | transformers 버전 ≥ 4.52 확인. 안 되면 폐기 |

---

## 5. (데이터 마무리 후) Step 6–7 추가 실행

데이터 마무리 + 정제 후 (`v3/data_clean/`):

### 5.1 50 example smoke 학습 데이터 준비

```bash
# Phase 0 정제 + Phase 1 압축 + Phase 3 jsonl 빌드 일부 사용
python v3/scripts/v3_build_sft_jsonl.py \
    --data-root v3/data_clean \
    --output v3/tmp/smoke_50.jsonl \
    --max-examples 50 \
    --chat-template gemma \
    --sites mid-traffic-5

# GCS 업로드
gsutil cp v3/tmp/smoke_50.jsonl gs://<bucket>/v3/validate/smoke_50.jsonl
```

### 5.2 holdout 추론 prompt 준비

```bash
# holdout 사이트 1개 (예: 토스) 의 compact input prompt 만 추출
python v3/scripts/v3_make_eval_prompt.py \
    --site toss \
    --output v3/tmp/eval_prompt_toss.txt
gsutil cp v3/tmp/eval_prompt_toss.txt gs://<bucket>/v3/validate/eval_prompt_toss.txt
```

### 5.3 yaml 수정 후 재실행

`gemma4_validate.yaml` 의 args 를 다음으로 교체:
```yaml
      args:
        - --model-id=google/gemma-4-E4B-it
        - --train-file=gs://<bucket>/v3/validate/smoke_50.jsonl
        - --eval-prompt-file=gs://<bucket>/v3/validate/eval_prompt_toss.txt
        - --report-out=gs://<bucket>/v3/validate/gemma4-validate-report-full.json
```

`--skip-smoke` 옵션 제거. 다시 launch (위 §3).

### 5.4 최종 결과 해석

step 6 pass + step 7 pass (한국어 비율 ≥ 80%) → **Track B 본 학습 GO**.
어느 하나라도 fail → Track B 폐기.

---

## 6. 비용 / 시간 가이드

| 단계 | 시간 | 비용 |
|---|---|---|
| 컨테이너 빌드 + 푸시 | 5–10분 | $0 (local) |
| Step 1–5 launch (skip-smoke) | ~25분 | ~$3 |
| (데이터 후) Step 6–7 launch | ~35분 (smoke 학습 10분 포함) | ~$5 |
| **총** | ~1시간 | **~$5–8** |

본 학습 ($30, 8h) 의 ~10% 비용으로 R3-type 함정 차단.

---

## 7. cleanup

검증 끝나면:
```bash
# 임시 GCS 파일 삭제 (보고서는 보관 권장)
gsutil rm gs://<bucket>/v3/validate/smoke_50.jsonl
gsutil rm gs://<bucket>/v3/validate/eval_prompt_toss.txt

# (선택) 컨테이너 이미지 삭제 — Track B 폐기 결정 시
gcloud container images delete gcr.io/$PROJECT_ID/gemma4-validate:v3 --quiet
```
