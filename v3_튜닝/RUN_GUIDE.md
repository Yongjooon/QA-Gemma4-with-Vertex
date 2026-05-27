# v3 튜닝 실행 가이드

PLAN.md 에 정의된 24h staged off-ramp 의 **각 phase 별 실행 명령**.

각 phase 끝에 **게이트 통과 시 즉시 deploy + 종료**. 더 좋아지길 욕심내지 말 것.

---

## 사전 준비

### 입력 데이터 디렉터리 구성
```
v3_튜닝/data/site_inputs/
├── naver/
│   ├── site-summary.json
│   └── analysis-summary.json
├── kakaobank/
│   ├── site-summary.json
│   └── analysis-summary.json
├── google/
├── 11st/
└── musinsa/
```

추론 엔드포인트:
```bash
export INFER_ENDPOINT="http://<ai-server>:8000/generate"
```

---

## Phase 1 — 무료 수정 (Hour 0-1)

### 1.1 model_service.py 패치
```bash
# 추론 서버에서:
cp /app/model_service.py /app/model_service.py.bak

# v3_튜닝/scripts/phase1_patch.md 를 보고 수동 적용:
#  - sampling_kwargs 에 temperature=0.6, repetition_penalty=1.1, frequency_penalty=0.3, top_p=0.9
#  - _slim_site_summary 의 avoid_auto_generation 필터 제거
```

### 1.2 환경변수 + 서버 재시작
```bash
export USE_GUIDED_JSON=1
systemctl restart autoqa-inference
```

### 1.3 NAVER 입력 재추론
```bash
curl -X POST $INFER_ENDPOINT -H "Content-Type: application/json" \
  -d @v3_튜닝/data/site_inputs/naver/site-summary.json \
  > v3_튜닝/eval/phase1_naver.json

# 또는 wrapper 스크립트가 있다면:
python infer.py --site naver --out v3_튜닝/eval/phase1_naver.json
```

### 1.4 게이트 측정
```bash
python "v3_튜닝/scripts/measure_metrics.py" \
  "v3_튜닝/eval/phase1_naver.json" \
  --analysis "v3_튜닝/data/site_inputs/naver/analysis-summary.json" \
  --label "Phase 1 (sampling+filter fix)" \
  --out "v3_튜닝/eval/phase1_metrics.json"
```

### 1.5 분기
- **5/5 게이트 통과** → 🎯 deploy, 종료. **학습 0시간.**
- 부분 통과 → Phase 2 로

---

## Phase 2 — 진단 (Hour 1-3)

### 2.1 Stage A 어댑터로 5 사이트 추론
```bash
mkdir -p v3_튜닝/eval/stage_a_outputs v3_튜닝/eval/stage_c_outputs

# Stage A 어댑터 export
export LORA_PATH="/path/to/outputs/qwen3-stage-a-v1-adapter"
systemctl restart autoqa-inference

for site in naver kakaobank google 11st musinsa; do
  curl -X POST $INFER_ENDPOINT -H "Content-Type: application/json" \
    -d @v3_튜닝/data/site_inputs/$site/site-summary.json \
    > v3_튜닝/eval/stage_a_outputs/$site.json
done

# Stage C 로 복귀
export LORA_PATH="/path/to/outputs/qwen3-stage-c-final"
systemctl restart autoqa-inference

for site in naver kakaobank google 11st musinsa; do
  curl -X POST $INFER_ENDPOINT -H "Content-Type: application/json" \
    -d @v3_튜닝/data/site_inputs/$site/site-summary.json \
    > v3_튜닝/eval/stage_c_outputs/$site.json
done
```

### 2.2 진단 실행
```bash
python "v3_튜닝/scripts/diagnostic_compare.py" \
  --stage-a-dir v3_튜닝/eval/stage_a_outputs \
  --stage-c-dir v3_튜닝/eval/stage_c_outputs \
  --analysis-dir v3_튜닝/data/site_inputs \
  --sites naver,kakaobank,google,11st,musinsa \
  --out v3_튜닝/eval/phase2_diagnostic.json
```

### 2.3 분기
verdict 출력 확인:
- `STAGE_A_BETTER_ROLLBACK_RECOMMENDED` → Stage A 어댑터로 영구 전환 + Phase 1 sampling 유지 → deploy. **3h 종료.**
- `STAGE_C_BETTER_OR_EQUAL_PROCEED_TO_PHASE_3` → Phase 3 진입
- `MIXED_ANALYZE_PER_SITE` → 사이트별 분석 (보통 Phase 3 진입)

---

## Phase 3 — 데이터 큐레이션 + Mini SFT (Hour 3-12)

### Phase 3a — Self-generated positive 수집 (Hour 3-7)

```bash
# 20 사이트 × 8 sampling = 160 출력
python "v3_튜닝/scripts/collect_self_positives.py" \
  --inputs-dir v3_튜닝/data/site_inputs \
  --out-dir v3_튜닝/data/self_generated \
  --sites naver,kakaobank,google,11st,musinsa,bestbuy,ebay,amazon,figma,github,linkedin,instagram,facebook,wanted,saramin,hira,nts,nhis,shinhan,kbstar \
  --samples-per-site 8 \
  --temperature 1.0 \
  --top-p 0.95 \
  --mode http \
  --endpoint $INFER_ENDPOINT
```

각 사이트당 best-1 이 `data/self_generated/<site>/best.json` 에 저장됨.

### Phase 3b — 수작업 카테고리 보강 (Hour 7-10)

PLAN.md §Phase 3b 의 목표 분포를 만족하도록 30개 수작업:
- `data/manual_augmented/search_flow/` — TEMPLATE_search_naver_01.json 참고
- `data/manual_augmented/capture_variable/` — TEMPLATE_capture_naver_01.json 참고
- `data/manual_augmented/multi_page/` — TEMPLATE_multi_naver_01.json 참고

각 시나리오 작성 후 검증:
```bash
python "v3_튜닝/scripts/measure_metrics.py" \
  "v3_튜닝/data/manual_augmented/search_flow/search_naver_02.json"
```

### Phase 3c — SFT dataset 빌드 + Mini SFT 학습 (Hour 10-12)

#### Dataset 빌드
```bash
python "v3_튜닝/scripts/build_sft_dataset.py" \
  --inputs-dir v3_튜닝/data/site_inputs \
  --self-gen-dir v3_튜닝/data/self_generated \
  --manual-dir v3_튜닝/data/manual_augmented \
  --teacher-dir v3/data_teacher \
  --max-total 200 \
  --out v3_튜닝/data/train_set.jsonl
```

출력 확인 — step type 분포가 목표(waitFor 30% / expect 30% / click 25% / capture 10% / fill+press 5%) 와 가까운지.

#### GCS 업로드
```bash
gsutil cp v3_튜닝/data/train_set.jsonl \
  gs://YOUR_GCS_BUCKET/v3/sft/qwen3-stage-a2-balanced-train.jsonl
```

#### Vertex AI 학습 제출
```bash
gcloud ai custom-jobs create \
  --region=us-central1 \
  --display-name=qwen3-stage-a2-balanced \
  --config=v3_튜닝/configs/vertex_qwen3_stage_a2_balanced.yaml
```

학습 시간: A100 1대 × ~200 예시 × 1 epoch ≈ 30-60분.

---

## Phase 4 — 평가 게이트 (Hour 12-14)

### 4.1 새 어댑터 다운로드
```bash
gsutil cp -r gs://YOUR_GCS_BUCKET/v3/outputs/qwen3-stage-a2-balanced \
  outputs/qwen3-stage-a2-balanced
```

### 4.2 새 어댑터로 5 사이트 추론
```bash
mkdir -p v3_튜닝/eval/stage_a2_outputs

export LORA_PATH="outputs/qwen3-stage-a2-balanced"
systemctl restart autoqa-inference

for site in naver kakaobank google 11st musinsa; do
  curl -X POST $INFER_ENDPOINT -H "Content-Type: application/json" \
    -d @v3_튜닝/data/site_inputs/$site/site-summary.json \
    > v3_튜닝/eval/stage_a2_outputs/$site.json
done
```

### 4.3 게이트 평가
```bash
python "v3_튜닝/scripts/eval_gate.py" \
  --new-outputs-dir v3_튜닝/eval/stage_a2_outputs \
  --analysis-dir v3_튜닝/data/site_inputs \
  --sanity9 v3/eval/qwen3-stage-c-eval-sanity9.json \
  --out v3_튜닝/eval/phase4_gates.json
```

### 4.4 Sanity9 회귀 검증 (별도)
```bash
# 기존 sanity9 runner 가 있다면:
python v3/eval/run_sanity9.py --adapter outputs/qwen3-stage-a2-balanced \
  --out v3_튜닝/eval/sanity9_stage_a2.json

# 비교:
python -c "
import json
old = json.load(open('v3/eval/qwen3-stage-c-eval-sanity9.json'))
new = json.load(open('v3_튜닝/eval/sanity9_stage_a2.json'))
print('validator_pass:', old.get('validator_pass_rate'), '→', new.get('validator_pass_rate'))
print('non_strict_json:', old.get('non_strict_json_rate'), '→', new.get('non_strict_json_rate'))
"
```

### 4.5 분기
- **모든 게이트 통과** + sanity9 회귀 ≤ 5%p → 🎯 Phase 6 deploy
- 일부 fail → Phase 5 재학습

---

## Phase 5 — 1회 재학습 버퍼 (Hour 14-22, 필요 시)

### 5.1 데이터 보강
부족한 카테고리에 +20개 추가 (수작업 또는 self-gen 추가 샘플링).

### 5.2 LR 절반 + 1 epoch 추가
```bash
# vertex_qwen3_stage_a2_balanced.yaml 복사 + 수정:
#   --learning_rate: 1.0e-5 → 5.0e-6
#   --num_train_epochs: 1 → 1 (기존 어댑터 위에서 1 epoch 더)
#   --resume_from_checkpoint: outputs/qwen3-stage-a2-balanced/checkpoint-final
```

다시 Phase 3c + Phase 4 반복.

---

## Phase 6 — Deploy (Hour 22-24)

```bash
# 최종 어댑터 deploy
export LORA_PATH="outputs/qwen3-stage-a2-balanced"  # 또는 retrain 버전
systemctl restart autoqa-inference

# 처음 10건 출력 sanity check (실 운영 데이터)
for i in 1..10; do
  # 운영 큐에서 task 꺼내서 추론 → 출력 확인
done

# 최종 결과 기록
echo "Deploy at $(date)" >> v3_튜닝/RESULT.md
python v3_튜닝/scripts/measure_metrics.py \
  v3_튜닝/eval/stage_a2_outputs/naver.json \
  --analysis v3_튜닝/data/site_inputs/naver/analysis-summary.json \
  --out v3_튜닝/eval/final_metrics.json
```

---

## 트러블슈팅

### Phase 1 패치 적용 후 JSON 무결성 떨어짐
- `repetition_penalty` 가 너무 높을 수 있음. 1.1 → 1.05 로 낮춰서 재시도
- 또는 `temperature` 0.6 → 0.4 로 낮춤

### Phase 3a self-gen 모든 출력이 collapse
- 현재 모델이 너무 강하게 attractor 에 갇힘 → temperature 1.2 로 더 올리거나
- Phase 3b 수작업 비중을 늘림 (manual 50% + teacher 50%, self-gen 비활성화)

### Phase 4 게이트 5/6 통과, multi_page 만 실패
- 학습 데이터의 multi-page 비율 부족 — manual_augmented/multi_page/ 에 10개 더 추가 후 재학습

### Vertex AI 작업이 OOM
- max_seq_length 28672 → 20480 으로 낮춤
- 또는 gradient_accumulation_steps 8 → 16
