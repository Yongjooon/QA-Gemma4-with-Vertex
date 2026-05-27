# v2 — Gemma 4 E4B 프로덕션 품질 재학습 작업 공간

> 작성일: 2026-04-28
> 베이스 모델: `google/gemma-4-E4B-it` (변경 없음)
> 학습 GPU: A100 40GB (변경 없음)
> v1 자산: 프로젝트 루트 그대로 보존 (수정/삭제 없음)

이 디렉토리는 **v2 작업 전용 작업 공간**. v1 의 어떤 파일도 건드리지 않고 v2 자료만 여기에 모음.

## 구조

```
v2/
├─ README.md                  # ← 이 파일 (v2 입구)
├─ docs/
│  └─ v2학습계획.md           # 4-Phase 학습 계획 본문
├─ scripts/                   # v2 전용 스크립트 (모두 신규, v1 코드 영향 없음)
│  ├─ v2_validate_suite.py    # contract validator + entropy 집계기
│  ├─ v2_consolidate_existing.py
│  └─ v2_convert_report_to_brief.py
└─ data/
   ├─ README.md               # 데이터 상태 + next-action
   ├─ briefs/                 # 신규 수집/변환 brief
   ├─ teacher_outputs/        # (예정) 멀티 LLM teacher raw 출력
   ├─ judged/                 # (예정) best-of-N 통과 suite
   ├─ sft/                    # (예정) Phase 1 SFT 학습 jsonl
   ├─ rft/                    # (예정) Phase 2 RFT 학습 jsonl
   ├─ dpo/                    # (예정) Phase 3 DPO 학습 jsonl
   ├─ eval/                   # (예정) held-out + judge rubric
   ├─ seed/                   # v1 자산 통합 (복사본만, 원본 무손)
   └─ manifests/              # 인벤토리 + 검증 결과
```

## v1 자산 변경 여부 — 없음

이 작업에서 다음 디렉토리/파일은 **읽기만 했고 수정/삭제 없음**:
- `qa 분석/` (gmarket 21 페이지 brief + reference QA + final-report)
- `testInput/` (11 외부 사이트 final-report)
- `scratch/` (v1 빌더, reference-qa-*.json) — v2 스크립트는 `v2/scripts/` 에 별도
- `data/qa_stage{1,2,3}/`, `data/processed/mind2web/` (v1 학습 jsonl)
- `train.py`, `dataset.py`, `config.py`, `worker.py`, `proxy.py` 등 코드
- `vertex_jobs/`, `outputs/`, `inference/`, `docs/` 의 v1 문서들
- `README.md` 루트

`git diff HEAD` 가 비어 있으니 추적 파일은 손대지 않음을 보장.

## 빠른 시작

```bash
# 1. 시드 통합 (v1 자산 → v2/data/seed/)
python v2/scripts/v2_consolidate_existing.py

# 2. 외부 final-report → brief 변환 (v2/data/briefs/{category}/{site}/...)
python v2/scripts/v2_convert_report_to_brief.py

# 3. validator 사용
python v2/scripts/v2_validate_suite.py \
  v2/data/seed/suites/ecommerce/gmarket/p001_www_gmarket_co_kr_/reference-qa.json \
  v2/data/seed/briefs/ecommerce/gmarket/p001_www_gmarket_co_kr_/scenario-brief.json
```

## 진행 현황 (2026-04-28 기준)

| 항목 | 상태 |
|---|---|
| Phase 0.1 — Validator 작성 | ✅ |
| Phase 0.2 — v1 baseline 측정 | ⏸ (스크립트 있음, 정식 측정 미실행) |
| Phase 0.3 — 기존 자산 인벤토리 + 통합 | ✅ (gmarket 20 + 외부 11 = 31 페이지) |
| Phase 0.3a — final-report → brief 변환 | ✅ (외부 11 사이트) |
| Phase 0.4 — 신규 사이트 brief 수집 | ⏳ (외부 페이지 분석 도구 필요, 58 사이트 ~460 brief) |
| Phase 0.5 — 도메인 stratify 사이트 타겟 정의 | ⏳ (manifests/site_targets.json 미작성) |
| Phase 0.6 — Teacher 프롬프트 8 archetype 작성 | ⏳ |
| Phase 0.7 — 멀티 teacher 호출 파이프라인 | ⏳ (API key 필요) |
| Phase 0.8 — Best-of-N judge | ⏳ |
| Phase 0.9 — SFT jsonl 빌드 | ⏳ |
| Phase 1 — SFT 학습 | ⏳ |
| Phase 2 — RFT | ⏳ |
| Phase 3 — DPO | ⏳ |

학습 계획 본문: [`v2/docs/v2학습계획.md`](docs/v2학습계획.md)
데이터 상태 + next-action: [`v2/data/README.md`](data/README.md)
