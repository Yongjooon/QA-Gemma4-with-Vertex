# v3 — Qwen3-8B QA Scenario Generator (production fine-tune)

End-to-end pipeline for fine-tuning Qwen3-8B on Playwright QA scenario generation.
Single-track (Track A only, Track B Gemma4 dropped). Stage A SFT → Stage C DPO →
Stage D vLLM serve with guided_json.

**Plan doc**: [docs/v3학습계획_확정.md](docs/v3학습계획_확정.md) (v3.2.2)
**Status**: Phase 2-α teacher batch running. Stage A image building.

---

## TL;DR — what gets you a trained model

```powershell
# 1. data prep (one-time, ~3h elapsed)
python v3/scripts/v3_cleanse_min.py
python v3/scripts/v3_compact_inputs.py
python v3/scripts/v3_synthesize_dpo_negatives.py
python v3/scripts/v3_call_teacher.py prepare-prompts

# 2. codex teacher batch (76 calls, ~16h wall-clock)
powershell -ExecutionPolicy Bypass -File v3/scripts/run_codex_batch.ps1 -TimeoutSec 1200

# 3. post-codex orchestration (~5min)
.\v3\scripts\run_post_codex.ps1

# 4. (in parallel with #2) Docker images
docker build -t gcr.io/.../qwen3-stage-a-v3 -f v3/scripts/training/Dockerfile.qwen3 .
docker push gcr.io/.../qwen3-stage-a-v3

# 5. Vertex AI training
python v3/scripts/v3_hp_sweep_launch.py        # 4 trials in parallel, ~3h
python v3/scripts/v3_hp_sweep_select.py        # pick best config
gcloud ai custom-jobs create --config=v3/scripts/training/vertex_qwen3_stage_a.yaml  # ~10h
# (Stage A 평가) → Stage C DPO launch
gcloud ai custom-jobs create --config=v3/scripts/training/vertex_qwen3_stage_c_dpo.yaml  # ~6h

# 6. Stage D deploy
python v3/scripts/v3_stage_d_deploy.py --stage-a-adapter gs://.../v3/outputs/qwen3-stage-a-v1/best \
    --stage-c-adapter gs://.../v3/outputs/qwen3-stage-c-dpo/best
```

---

## Pipeline overview

```
┌────────────────┐
│  v3/data/      │  139 sites × ~107 scenarios = 14,614 (user-curated)
└────────┬───────┘
         │
         ▼  Phase 0: minimal cleansing (3h)
┌────────────────┐
│ data_clean/    │  12,709 scenarios (avoid_auto + ineligible separated)
│ data_avoided/  │  1,522 (DPO rejected asset)
│ data_inelig./  │  330   (DPO rejected asset)
└────────┬───────┘
         │
         ▼  Phase 1: input compression (16× reduction)
┌────────────────┐
│ compact-input.json per site  │  median 9-10K tokens
└────────┬───────┘
         │
         ▼  Phase 2-α: codex teacher boost (~76 calls × 14min, ~16h)
┌────────────────┐
│ data_teacher/  │  ~7,600 high-diversity scenarios (claude/gpt-5.5)
└────────┬───────┘
         │
         ▼  Phase 2-β: rule-based DPO negatives
┌────────────────┐
│ data/dpo/pre_dpo_pairs.jsonl  │  7,791 pairs (5 corruption classes)
└────────┬───────┘
         │
         ▼  Phase 3: SFT JSONL build (facet-conditional + chunking)
┌────────────────┐
│ data/sft/qwen3-stage-a-v1-{train,val,test}.jsonl  │  ~4,000 rows
└────────┬───────┘
         │
         ▼  HP sweep (4 trials × 3h parallel)
┌────────────────┐
│ best (lr, lora_r, dropout)  │
└────────┬───────┘
         │
         ▼  Stage A SFT (Vertex A100 FLEX_START, ~10h, $40)
┌────────────────┐
│ qwen3-stage-a-v1 LoRA adapter  │
└────────┬───────┘
         │
         ▼  Stage A eval (guided_json off — 학습 자체 능력 측정)
         │  → validator pass ≥ 85% expected
         │
         ▼  Stage C DPO (always-run, $50, 6h)
┌────────────────┐
│ qwen3-stage-c-dpo LoRA adapter  │
└────────┬───────┘
         │
         ▼  Stage D: merge + FP8 quant + vLLM guided_json (L40S)
┌────────────────┐
│ Production endpoint  │  validator pass ≥ 92% target
└────────────────┘
```

---

## Directory structure

```
v3/
├── docs/
│   ├── v3학습계획_확정.md       # plan v3.2.2 (source of truth)
│   ├── teacher프롬프트.md       # teacher call template
│   ├── suite_schema.json        # vLLM guided_json schema
│   └── 사이트목록.md            # 139 sites covered
│
├── data/                        # original (read-only after Phase 0)
│   └── {site}/
│       ├── site-summary.json
│       ├── analysis-summary.json
│       └── {site}_scenarios_part{1,2,3}_*.json
│
├── data_clean/                  # Phase 0 output (training base)
│   └── {site}/
│       ├── site-summary.json
│       ├── analysis-summary.json
│       ├── compact-input.json   # Phase 1 output
│       └── {site}_scenarios_part*.json
│
├── data_avoided/                # DPO rejected asset
├── data_ineligible/             # DPO rejected asset
├── data_thin/                   # genius, gmarket (all-thin sites)
├── data_old_bak/                # legacy .bak files
│
├── data_teacher_prompts/        # Phase 2-α input (76 files)
├── data_teacher_responses/      # codex raw output
├── data_teacher/                # validated suites
├── data_teacher_rejected/       # validation failures (DPO asset)
│
├── data/sft/                    # Phase 3 output
│   ├── qwen3-stage-a-v1-train.jsonl
│   ├── qwen3-stage-a-v1-val.jsonl
│   └── qwen3-stage-a-v1-test.jsonl
│
├── data/dpo/
│   └── pre_dpo_pairs.jsonl      # Stage C input (7,791 pairs)
│
└── scripts/
    ├── v3_cleanse_min.py        # Phase 0
    ├── v3_compact_inputs.py     # Phase 1
    ├── v3_call_teacher.py       # Phase 2-α (prepare/collect modes)
    ├── v3_synthesize_dpo_negatives.py  # Phase 2-β
    ├── v3_build_sft_jsonl.py    # Phase 3
    ├── v3_hp_sweep_launch.py    # HP sweep
    ├── v3_hp_sweep_select.py
    ├── v3_eval_runner.py        # Stage A/C/D eval (vLLM + guided_json)
    ├── v3_stage_d_deploy.py     # Stage D production deploy
    ├── run_codex_batch.ps1      # codex CLI batch (Phase 2-α)
    ├── run_post_codex.ps1       # post-codex orchestration
    └── training/
        ├── Dockerfile.qwen3          # Stage A image
        ├── Dockerfile.qwen3_dpo      # Stage C image (extends Stage A)
        ├── train_qwen3_qlora.py      # Stage A trainer (NEFTune + schema-mask)
        ├── train_qwen3_dpo.py        # Stage C DPO trainer
        ├── merge_qwen3_lora.py       # LoRA → base merge
        ├── submit_with_auto_requeue.py  # preemption recovery wrapper
        ├── build_images.sh
        ├── vertex_qwen3_stage_a.yaml      # Stage A Vertex job spec
        └── vertex_qwen3_stage_c_dpo.yaml  # Stage C Vertex job spec
```

---

## Key v3 design decisions

### 1. Track A 단독 (no Gemma4)
한국어 사용자 우선 → Qwen3-8B 단독. v2 검증된 stack 100% 재사용.

### 2. Facet-conditional training
3-part site data (smoke/regression/e2e × interactive × cross-cutting) 가 disjoint
카테고리. `[FACET]` hint 로 ambiguity 제거.

### 3. v3 enhancements (4 levers)
| Lever | 적용 위치 | Status |
|---|---|---|
| L1 vLLM guided_json | inference (Stage D) | wired in `v3_eval_runner.py` + `v3_stage_d_deploy.py` |
| L2 NEFTune α=5 | training (forward hook) | wired in `train_qwen3_qlora.py` |
| L3 sequence packing | data loader | **stretch** (deferred) |
| L5 schema-aware loss mask | loss function | wired in `WeightedTrainer.compute_loss` |

### 4. Stage C DPO always-run (not conditional)
8,000 audit-based contract-aware negatives. SFT 만으로 못 가르치는 "이런 패턴
만들지 마" 를 명시 학습. +2-4%p validator pass.

### 5. max_seq_length = 32K + max_new_tokens = 20K
v2 평가 0% 의 원인 (5K cutoff) 해소. 38% part 파일이 14K 출력 초과해도 fit.

---

## Codex CLI tips (Phase 2-α gotchas)

`~/.codex/config.toml`:
```toml
model = "gpt-5.5"
model_reasoning_effort = "low"   # high → low: ~2x speedup, quality OK
```

PowerShell batch:
```powershell
.\v3\scripts\run_codex_batch.ps1 -TimeoutSec 1200
```

Known gotchas:
- Stale tmp dirs (`~/.codex/tmp/arg0/*`) → 다음 batch 호출 전부 fail. 정리 필요.
- CLI `-c model_reasoning_effort=X` silently ignored. config.toml 만 적용 보장.
- Plugin sync 403 Forbidden → transient. resumable 이라 재실행 시 자동 retry.

자세한 사항: [memory/codex_cli_batch_lessons.md](../.claude/projects/.../memory/codex_cli_batch_lessons.md)

---

## Vertex AI launches

### HP sweep (4 trials parallel)
```powershell
python v3/scripts/v3_hp_sweep_launch.py        # ~3h
python v3/scripts/v3_hp_sweep_select.py        # picks best
```

### Stage A SFT
```powershell
gcloud ai custom-jobs create `
  --region=us-central1 `
  --display-name=v3-qwen3-stage-a-v1 `
  --config=v3/scripts/training/vertex_qwen3_stage_a.yaml
```

### Stage C DPO (always-run, after Stage A best checkpoint)
yaml의 `--stage_a_adapter` 를 best checkpoint 로 갱신 후:
```powershell
gcloud ai custom-jobs create `
  --config=v3/scripts/training/vertex_qwen3_stage_c_dpo.yaml
```

### Stage D deploy (local L40S 또는 Vertex Endpoint)
```powershell
python v3/scripts/v3_stage_d_deploy.py `
  --stage-a-adapter gs://.../v3/outputs/qwen3-stage-a-v1/best `
  --stage-c-adapter gs://.../v3/outputs/qwen3-stage-c-dpo/best
```

---

## Pass criteria (Stage D 최종)

| # | 지표 | 목표 |
|---|---|---|
| 1 | validator pass rate (test 19 sites) | ≥ 92% |
| 2 | scenario count (per site avg) | 25-40 |
| 3 | nodeId hallucination rate | ≤ 3% |
| 4 | mojibake 출력 | 0% |
| 5 | L40S latency (30 시나리오) | ≤ 15초 |
| 6 | 종합 점수 | ≥ 0.70 |
| 7 | 한국어 사이트 단독 점수 | ≥ 0.70 |
| 8 | contract violation rate (Stage D) | ≤ 1% |
| 9 | avoid_auto_generation 생성률 | ≤ 0.5% |

예상 결과: validator pass **95-97%** (마진 +3-5%p).
