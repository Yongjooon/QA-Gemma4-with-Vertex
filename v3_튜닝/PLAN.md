# v3 모델 튜닝 계획 — 24h Mode Collapse 해결

생성일: 2026-05-18
대상 모델: `outputs/qwen3-stage-c-final` (Qwen3-8B + Stage A SFT + Stage C DPO 머지 LoRA)
문제: NAVER 추론 출력에서 60개 시나리오 전부 `auth_entry`/`waitFor` only 로 mode collapse

---

## 1. 문제 진단 요약

### 1.1 관찰된 실패 모드
- **카테고리 collapse**: 60개 시나리오 100% `@auth_entry`, Suite 제목이 명시한 `auth + content + external + capture + query` 중 auth 만 출력
- **Step type collapse**: 132개 step 전부 `waitFor`. `click`/`expect`/`capture` 0개
- **NodeId collapse**: 참조 nodeId 단 2개 (`node-460`, `node-465`)
- **Page collapse**: 3페이지 입력 중 `/` 만 사용
- **Reasoning duplication**: 60개 reasoning 텍스트 글자 단위 동일
- **자기모순**: Suite description 에 *"waitFor + click 조합"* 적어놓고 click step 0개

### 1.2 근본 원인 가설
1. **Sampling**: `temperature=0.0` greedy decoding + repetition penalty 부재 → 결정론적 mode collapse
2. **Prompt 필터링**: `_slim_site_summary` 가 `avoid_auto_generation` 패턴 (search, primary-cta, global-nav) 제거 → 모델이 카테고리 존재 자체를 모름
3. **Training data 편향**: Teacher data 자체가 waitFor 40% / click 10% 편향. 모델이 이 편향을 증폭
4. **DPO 의도치 않은 부작용 가능성**: Stage A SFT 는 unique nodeId 30+ 였는데 Stage C 후 2개로 collapse → DPO preference 가 "단순/안전" 으로 밀었을 가능성

---

## 2. 목표 지표 (게이트)

| 지표 | 현재 | 게이트 | 비고 |
|---|---|---|---|
| step_type 종류 / 시나리오 평균 | 1.0 | ≥ 2.5 | click/expect/waitFor 혼합 |
| unique_nodeIds / scenarios | 0.03 | ≥ 0.3 | 시나리오 다양성 |
| category coverage | 1/7 | ≥ 4/7 | 패턴 분포 |
| multi_page coverage | 1/3 | 3/3 | 페이지 전부 사용 |
| validator_pass_rate | sanity9 baseline | 회귀 ≤ -5%p | **빨간 줄** |
| non_strict_json_rate | sanity9 baseline | 회귀 X | **빨간 줄** |

---

## 3. Staged Off-Ramp 실행 계획

각 단계 끝에 게이트 통과 시 **즉시 종료 / deploy**. 최악의 경우만 Phase 5 까지.

### Phase 1 — 무료 수정 (Hour 0-1)

학습 없이 inference 코드만 수정. 가장 ROI 큰 단일 단계.

**1.1 Sampling 변경** (`model_service.py` `generate_scenarios`):
```python
sampling_kwargs = {
    "max_tokens": max_new_tokens,
    "temperature": 0.6,           # 0.0 → 0.6
    "top_p": 0.9,
    "repetition_penalty": 1.1,    # 신규
    "frequency_penalty": 0.3,     # 신규
    "skip_special_tokens": True,
    "stop": ["<|im_end|>", "<|endoftext|>"],
}
```

**1.2 `_slim_site_summary` 필터 제거**:
```python
# avoid_auto_generation 필터 제거 → 모델이 모든 패턴을 보게 함
patterns = [{k: p[k] for k in pkeys if k in p}
            for p in (s.get("functionalPatterns") or [])
            if isinstance(p, dict)]
```

**1.3 Guided JSON 활성화** (환경변수):
```
USE_GUIDED_JSON=1
```

**1.4 측정**: NAVER 입력 재추론 → 게이트 6개 체크.

**Exit 조건**: 게이트 모두 통과 → 즉시 deploy. 학습 0 시간 종료.

---

### Phase 2 — 진단 (Hour 1-3)

Phase 1 으로 부족하면 어느 학습 단계에서 collapse 가 생겼는지 식별.

**2.1 비교 추론**:
- Stage A only (`outputs/qwen3-stage-a-v1-adapter`) × 5 사이트
- Stage C (`outputs/qwen3-stage-c-final`) × 5 사이트
- 사이트: naver, kakaobank, google, 11st, musinsa

**2.2 결과별 분기**:
- **Stage A 가 멀쩡** → Stage A 어댑터로 롤백 + Phase 1 설정 → deploy. Hour 3 종료.
- **둘 다 collapse** → Phase 3 진입.

---

### Phase 3 — 데이터 큐레이션 + Mini SFT (Hour 3-12)

#### Phase 3a — Self-generated positive 수집 (Hour 3-7)

현재 모델로 high-temperature sampling → validator + diversity score 로 best 선별.

```python
# 20 사이트 × 8 sampling = 160 출력
# temperature=1.0, top_p=0.95
# diversity_score = len(step_types)*3 + len(unique_nids) + len(categories)*2
# 사이트당 best-1 → 20 high-quality positive
```

스크립트: `v3_튜닝/scripts/collect_self_positives.py`

#### Phase 3b — 수작업 카테고리 gap 메우기 (Hour 7-10)

Self-gen 으로 부족한 카테고리만 수작업 보강:
- `search_flow` (fill + press Enter + expect URL) × 10
- `capture_variable` (text capture + toChangeFromStored) × 10
- `multi_page_journey` (3페이지 traversal) × 10

기존 `v3/data_teacher/` 의 validator-passing 시나리오 일부 + 위 30개 + self-gen 20개 = **100-150개**

**목표 분포 (반드시 만족)**:
- step types: waitFor 30% / expect 30% / click 25% / capture 10% / fill+press 5%
- categories: search 20% / external 20% / tab 15% / detail 15% / auth 10% / cta 10% / capture 10%
- multi-page: 시나리오의 70%+ 가 2페이지 이상 사용

#### Phase 3c — Mini SFT 학습 (Hour 10-12)

```yaml
# v3_튜닝/configs/vertex_qwen3_stage_a2_balanced.yaml
output_dir: outputs/qwen3-stage-a2-balanced
resume_from_checkpoint: outputs/qwen3-stage-a-v1-adapter  # Stage A 위에서 시작 (DPO 누적 회피)
learning_rate: 1.0e-5                                      # Stage A 의 절반
num_train_epochs: 1
warmup_ratio: 0.1
lora_r: 32
lora_alpha: 64
max_seq_length: 16384
```

GPU L4/A100 1대 × 100-150 예시 × 1 epoch ≈ 30-60 분.

---

### Phase 4 — 평가 게이트 (Hour 12-14)

기존 `v3/eval/qwen3-stage-c-eval-sanity9.json` 셋 + diversity 지표 동시 측정.

**Pass 조건**: §2 게이트 6개 전부 통과.

**Fail 시**: Phase 5 재학습.

---

### Phase 5 — 1회 재학습 버퍼 (Hour 14-22)

- LR 5e-6 으로 절반 + epoch 1 추가
- 부족 카테고리 +20 데이터 추가
- 1회 재학습 (1-2h) + 재평가 (1h)

3회 이상 fail 이면 Phase 3a 의 self-gen 품질 문제. 24h 내 거기까진 가지 않는 게 정상.

---

### Phase 6 — Deploy + 모니터링 (Hour 22-24)

- `LORA_PATH` 환경변수를 새 어댑터 경로로 갱신
- 첫 10건 출력 sanity check
- `v3_튜닝/RESULT.md` 에 최종 결과 기록

---

## 4. 성공 확률 × 종료 시점 기대치

| 시나리오 | 확률 | 종료 | 회복 |
|---|---|---|---|
| Phase 1 만으로 통과 | 30-40% | **1h** | 60-70% |
| Phase 2 에서 Stage A 롤백 | 20-30% | **3h** | 70-80% |
| Phase 3 SFT 1회 성공 | 30-40% | **12-14h** | 85-95% |
| Phase 3 + 1회 재학습 | 10-15% | **18-22h** | 90-95% |
| 24h 미해결 | < 5% | — | — |

기댓값: 70% 확률 12h 내, 95%+ 확률 22h 내 종료.

---

## 5. 폴더 구조

```
v3_튜닝/
├── PLAN.md                       # 이 문서
├── PROGRESS.md                   # 단계별 진행 기록
├── RESULT.md                     # 최종 결과 (Phase 6)
├── scripts/
│   ├── apply_phase1_fixes.py     # Phase 1 패치 적용
│   ├── measure_metrics.py        # 게이트 지표 측정
│   ├── diagnostic_compare.py     # Phase 2 비교
│   ├── collect_self_positives.py # Phase 3a 자가 생성
│   └── build_sft_dataset.py      # Phase 3b 데이터셋 빌드
├── configs/
│   └── vertex_qwen3_stage_a2_balanced.yaml  # Phase 3c 학습 설정
├── data/
│   ├── self_generated/           # Phase 3a 출력
│   ├── manual_augmented/         # Phase 3b 수작업
│   └── train_set.jsonl           # Phase 3 최종 학습 데이터
└── eval/
    ├── phase1_metrics.json
    ├── phase2_diagnostic.json
    └── phase4_gates.json
```

---

## 6. 진행 원칙

1. **각 단계 끝에 측정** — 측정 안 한 채로 다음 단계 진행 금지
2. **게이트 통과 시 즉시 종료** — 더 좋아질 거란 욕심 X
3. **PROGRESS.md 에 실시간 기록** — 어느 단계에서 멈췄는지 명확히
4. **빨간 줄 지표 회귀 시 무조건 retrain** — diversity 올린다고 무결성 떨어뜨리면 의미 없음
