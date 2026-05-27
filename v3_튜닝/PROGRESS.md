# v3 튜닝 진행 기록

## Phase 0 — 초기 진단 (완료, 2026-05-18)

### 입력 분석
- 입력: NAVER `scenarios.json` (60개 시나리오)
- Mode collapse 확인됨: 60개 전부 `auth_entry` + `waitFor` only

### Baseline 측정 결과 (`v3_튜닝/eval/baseline_metrics.json`)

```
[FAIL] step_type_diversity_per_scenario: 1.0   (gate >= 2.5)
[FAIL] unique_nodeIds_per_scenario     : 0.033 (gate >= 0.3)
[FAIL] category_coverage               : 2     (gate >= 4)
[N/A ] multi_page_coverage             : 1     (analysis 필요)
[FAIL] reasoning_duplication_rate      : 1.0   (gate <= 0.3)

Pass rate: 0/4 = 0%
```

### 비교: Teacher aug00 (`v3/data_teacher/naver/aug00_smoke_heavy_senior_qa.json`)
```
step types: {waitFor:100, expect:100, click:20, capture:6}
unique nodeIds: 33
[FAIL] step_type_diversity: 2.26 (gate 2.5 — 약간 미달)
[PASS] unique_nodeIds: 0.33
[PASS] category_coverage: 18
[PASS] reasoning_dup: 0.01
Pass rate: 3/4 = 75%
```

→ **Teacher 자체도 step_type_diversity 가 살짝 부족**. 모델이 이 약점을 100% 로 증폭시킴.

---

## 산출물 (Hour 0-1 작업 완료)

### 폴더 구조
```
v3_튜닝/
├── PLAN.md                                # 전체 24h 계획
├── PROGRESS.md                            # 본 파일
├── RUN_GUIDE.md                           # phase별 실행 명령
├── scripts/
│   ├── phase1_patch.md                    # model_service.py 패치 가이드
│   ├── measure_metrics.py                 # 게이트 지표 측정 (✓ 검증)
│   ├── reconstruct_baseline.py            # NAVER baseline 재구성 (✓ 실행)
│   ├── diagnostic_compare.py              # Phase 2 Stage A vs C 비교
│   ├── collect_self_positives.py          # Phase 3a self-gen
│   ├── build_sft_dataset.py               # Phase 3b dataset 빌드
│   └── eval_gate.py                       # Phase 4 게이트 평가
├── configs/
│   └── vertex_qwen3_stage_a2_balanced.yaml # Phase 3c 학습 설정
├── data/
│   ├── baseline/scenarios_baseline.json   # 재구성된 baseline (60 scenarios)
│   ├── self_generated/                    # Phase 3a 결과 (예정)
│   └── manual_augmented/
│       ├── README.md
│       ├── search_flow/TEMPLATE_search_naver_01.json     (✓ 게이트 검증)
│       ├── capture_variable/TEMPLATE_capture_naver_01.json (✓ 게이트 검증)
│       └── multi_page/TEMPLATE_multi_naver_01.json       (✓ 게이트 검증)
└── eval/
    └── baseline_metrics.json              # 0/4 게이트
```

### 검증된 도구
- `measure_metrics.py` 동작 확인: teacher aug00 측정 OK, baseline 측정 OK
- 3개 manual 템플릿 모두 step_type_diversity >= 2.0 확보

---

## 다음 단계 — 사용자가 추론 서버 환경에서 실행

이 워크트리는 **로컬 Windows** 입니다. 추론 서버는 별도 GPU 머신.
실제 phase 1-6 은 추론 서버에서 RUN_GUIDE.md 따라 진행.

### Phase 1 (Hour 0-1, 사용자 작업)
- [ ] model_service.py 에 phase1_patch.md 3개 변경 적용
- [ ] USE_GUIDED_JSON=1 환경변수 설정
- [ ] NAVER 입력 재추론
- [ ] measure_metrics.py 로 5게이트 측정 → `eval/phase1_metrics.json`
- [ ] 전부 통과 시 deploy + 종료. 불통과 시 Phase 2.

### Phase 2 (Hour 1-3)
- [ ] Stage A 어댑터 + Stage C 어댑터로 각각 5사이트 추론
- [ ] diagnostic_compare.py 실행
- [ ] verdict 에 따라 Stage A 롤백 OR Phase 3 진입

### Phase 3 (Hour 3-12)
- [ ] 3a: collect_self_positives.py 로 20사이트×8 sampling
- [ ] 3b: manual_augmented/ 에 30개 수작업 추가
- [ ] 3c: build_sft_dataset.py → GCS 업로드 → Vertex AI 학습

### Phase 4 (Hour 12-14)
- [ ] 새 어댑터로 5사이트 추론
- [ ] eval_gate.py 로 6게이트 평가
- [ ] sanity9 회귀 별도 검증

### Phase 5 (Hour 14-22, 필요 시)
- [ ] 데이터 +20개 추가
- [ ] LR 5e-6 으로 1회 재학습

### Phase 6 (Hour 22-24)
- [ ] LORA_PATH 갱신 + 서버 재시작
- [ ] 운영 task 10건 sanity check
- [ ] RESULT.md 작성

---

## 핵심 교훈 (메모리 후보)

1. **Teacher data 의 step_type 불균형이 collapse 의 근본 원인**
   - aug00/aug01 둘 다 waitFor 40% / click 8-12% 편향
   - 모델이 이 편향을 100% 로 증폭

2. **`avoid_auto_generation` 필터의 의도하지 않은 결과**
   - low-confidence 패턴을 사전 제거하면 모델이 카테고리 존재 자체를 모름
   - 필터는 post-validator 에서만 적용해야 함

3. **temperature=0.0 + repetition_penalty 부재 = 결정론적 collapse**
   - greedy decoding 이 mode collapse 의 직접 trigger
   - 60개 reasoning 글자단위 동일 = 100% dup rate

4. **DPO 가 collapse 의 원인일 수도 있음 (Phase 2 진단 필요)**
   - Stage A SFT data 는 unique nodeId 33개인데 출력은 2개
   - DPO preference 가 "단순/안전" 으로 밀었을 가능성
