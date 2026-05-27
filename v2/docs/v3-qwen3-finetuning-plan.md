# v3 파인튜닝 계획 — Qwen3-8B + Thinking-Aware

> **상태**: 학습 진행 중 (2026-05-04 launch).
> **선행 문서**: [`v2학습계획.md`](v2학습계획.md) — Gemma 기준 3대 목표·RFT/DPO 구조 정의. 본 문서는 그 위에 모델/모드 변경분만 덮어씀.
> **변경 동기**: 자체 서버에서 Gemma-4-E4B Stage 3 merged_model의 추론 latency가 너무 큼 → 모델 교체.
> **루트 제약**: 모든 입출력·코드는 `v2/` 안에서만 다룸. `v2/` 바깥 파일 참조 금지.
>
> **2026-05-04 base model 정정**: 처음 `Qwen/Qwen3-8B-FP8` 로 잡았으나 학습 launch 시
> `ValueError: The model is quantized with FineGrainedFP8Config but you are passing
> a BitsAndBytesConfig` 발생. **FP8-prequantized 모델 위에 QLoRA NF4 추가 양자화는
> transformers 가 명시적으로 차단**. 본 계획에서 의도한 메모리 절감 (NF4 4-bit) 을
>유지하려면 base 를 non-FP8 으로 바꿔야 함. 따라서 base 를 **`Qwen/Qwen3-8B`** 로
> 정정. FP8 가속은 추론 단계 (vLLM 의 `--quantization fp8` 동적 양자화) 로 옮김.

---

## 0. TL;DR

| 항목 | v2 (Gemma 기준) | v3 (Qwen3 기준) |
|---|---|---|
| Base | google/gemma-4-E4B-it (~9GB) | **Qwen/Qwen3-8B** (~16GB bf16) |
| Precision | bf16 + 4-bit base (QLoRA) | **bf16 base → NF4 4-bit (QLoRA), bf16 compute** |
| Serving | Vertex Custom Job + worker.py 직접 로드 | **vLLM (OpenAI-compat 또는 단독)** |
| Thinking | 없음 | **학습 mixed (50% on / 50% off) / 추론 off** |
| Adapter | LoRA r=64 / alpha=128 | **LoRA r=32 / alpha=64** (보수적 — 데이터 22K에 비해 적정) |
| 학습 GPU | A100 40GB (FLEX_START) | **A100 40GB** (동일) |
| 추론 GPU | L4 24GB | **L40S 48GB** |
| 학습 컨텍스트 | 20K → 24K | **24K** (입력 18K + 출력 6K thinking 포함) |
| 추론 컨텍스트 | 24K | **32K** (vLLM에서 안전하게 확장) |
| 학습 데이터 | codex로 8K augment 가설 | **claude 701 + codex 103 = 804 suite / 22,059 시나리오 (실측 산출 완료)** |

**변경 안 되는 것**: [`v2학습계획.md` §1 3대 목표](v2학습계획.md), §3 서비스 맞춤 보장 정책, §4 시나리오 수 분포, §5 구체성 기준, §9 합격선 10항목, §10 위험 표.

---

## 1. v2/ 자산 위치 정리

### 1.1 데이터 (전부 `v2/data/` 안)
| 경로 | 용도 | 현황 |
|---|---|---|
| `v2/data/services/{site}/site-summary.json` | **추론 입력 1**: 사이트 요약 | 52 사이트 모두 존재 (avg 7K chars / max 28K) |
| `v2/data/services/{site}/analysis-summary.json` | **추론 입력 2**: 페이지별 통합 brief | 52 사이트 모두 존재 (avg 196K chars / max 614K) |
| `v2/data/web/{site}/pages/{p}/scenario-brief.json` | 페이지 단위 원본 brief | aggregator 입력 |
| `v2/data/teacher_inputs/{site}/aug{NNN}.json` | augment된 학습용 input | 1,344 파일 |
| `v2/data/teacher_outputs/claude/{site}/aug{NNN}.json` | claude teacher 출력 (suite + validation) | **701 / 16,638 시나리오 (validator pass 100%)** |
| `v2/data/teacher_outputs/codex/{site}/aug{NNN}.json` | codex teacher 출력 | **103 / 5,421 시나리오 (validator pass 100%, 542 미처리)** |
| `v2/data/manifests/training_manifest.json` | 파일별 quality tier·scenario 분포 인벤토리 | 작성 완료 |
| `v2/data/training/v2-suite-sft-{train,val}.jsonl` | 1차 SFT JSONL (Gemma용 포맷) | 1,158 + 128 examples — **v3에서는 새 빌더로 재생성** |
| `v2/data/seed/v1_legacy_qa_stage2/qa-sft-{train,val}.jsonl` | v1 SFT 자산 (gmarket 등 11 사이트 reference QA) | 102 + 18 examples — Stage 1 chain 보조 |
| `v2/data/seed/v1_legacy_qa_stage3/general-sft-{train,val}.jsonl` | v1 일반 시나리오 카탈로그 (1,800 + 200) | Stage 1 chain 보조 |
| `v2/data/sft/` | **v3 Stage A SFT JSONL 출력 위치** | 비어있음 (v3 빌더 산출) |
| `v2/data/rft/` | **v3 Stage B RFT 페어 위치** | 비어있음 |
| `v2/data/dpo/` | **v3 Stage C DPO 페어 위치** | 비어있음 |
| `v2/data/eval/` | **held-out 평가 산출 위치** | 비어있음 |
| `v2/data/judged/` | judge (codex) 평가 결과 위치 | 비어있음 |

### 1.2 스크립트 (전부 `v2/scripts/` 안)
- 기존: `v2_validate_suite.py`, `v2_aggregate_to_service.py`, `v2_augment.py`, `v2_archetype_prompts.py`, `v2_teacher_runner.py`, `v2_build_sft_jsonl.py` (Gemma용), `v2_build_training_manifest.py`
- **v3 신규**: `v2_build_sft_jsonl_qwen3.py`, `v2_eval_runner_qwen3.py`, `v2_rft_runner_qwen3.py`, `v2_dpo_pair_builder.py` (RFT/DPO 단계로 갈 때)

### 1.3 문서 (전부 `v2/docs/` 안)
- `v2학습계획.md` — Gemma 기준 원안 (참고용 유지)
- `v3-qwen3-finetuning-plan.md` — **본 문서**
- `contract_compact.md` — QA Execution Contract 압축본 (학습 input의 [CONTRACT] 섹션 소스, v2 안으로 복사 완료)

---

## 2. 데이터 자산 — 품질 분류와 이슈

### 2.1 품질 티어 (`avg_reasoning_len` 기준)
| 티어 | 파일 / 시나리오 | 특성 | thinking 학습 비율 |
|---|---|---|---|
| `manual`     | 88  / 2,495  | claude 초기 세션 detailed reasoning (≥100 chars) | **100%** |
| `auto-rich`  | 456 / 12,139 | auto-builder 정상 출력 (60–100 chars) | **70%** |
| `auto-lean`  | 157 / 2,004  | 짧은 auto reasoning (30–60 chars) | **30%** |
| `minimal` (codex) | 103 / 5,421 | codex (reasoning 필드 없음) | **0%** |

→ 전체 thinking 비율 ≈ 50% (Qwen 공식 권장 분포).

### 2.2 카테고리 / 우선순위 분포 (전체 22,059 시나리오)
- 카테고리: smoke 6,398 / regression 5,159 / e2e 4,001 / authSensitive 3,262 / contentDiscovery 1,873 / deferredDynamic 838 / externalNavigation 528
- 우선순위: P0 17,025 (77%) / P1 4,068 / P2 966
- 사이트: 52 도메인 (이커머스·금융·뉴스·SNS·정부·위키 등 다양)

### 2.3 알려진 이슈 → 빌더 정제 항목
| 이슈 | 영향 | 빌더 정제 |
|---|---|---|
| **한글 mojibake** (`회사소개`→`íì¬ìê°`) | 학습 시 출력에 깨진 한글 인쇄 가능 | 모든 text 필드에 latin-1→utf-8 휴리스틱 적용 |
| **node-None** auto-builder 흔적 | description의 nav 자리 None 흘러나옴 | **332 files cleanup 완료** (현재 0건) |
| **overlap 2건** (en_wiki/aug010, aug012) | 동일 input에 두 teacher 산출 | 빌더에서 claude 버전만 채택 |
| **codex 미완료 542 input** | 데이터 양 50% 손실 가능성 | v3 학습 후 codex/claude 추가 batch 재시작 검토 |

### 2.4 추론 입력 vs 학습 input 정렬
| | 추론 입력 (사용자 정의) | v2 teacher_inputs (학습용 원본) |
|---|---|---|
| site-summary | `v2/data/services/{site}/site-summary.json` | 동일 사이트의 같은 파일 |
| analysis-summary | `v2/data/services/{site}/analysis-summary.json` (raw) | `teacher_inputs/{site}/aug{NNN}.json` 안의 `analysis_summary` (augment + perturb 적용된 변형) |
| augmentation 메타 | **없음** | `augmentation` 필드로 mix·persona·perturb·priority 등 명시 |

→ **학습 데이터 정렬 정책**:
1. 학습 input의 `[SITE-SUMMARY]`는 사이트의 공식 site-summary 그대로 동봉.
2. 학습 input의 `[ANALYSIS-SUMMARY]`는 teacher_inputs의 augmented analysis_summary를 사용 (perturb·subset 효과 학습).
3. `augmentation` 메타는 학습 reasoning 섹션(thinking 블록)에서만 사용. **user message에는 노출 금지** (추론 사용자가 줄 수 없는 신호).
4. 이로써 추론 시 raw 2-파일만 받아도 학습 분포와 일치.

---

## 3. 입출력 형식 (v2학습계획.md §2 변형)

### 3.1 학습/추론 공통 입력
```
[CONTRACT]
{ v2/docs/contract_compact.md 그대로 }

[SITE-SUMMARY]
{ slim site-summary.json — pageGroups·functionalPatterns·scenarioClusters·assertionVocabulary·executionNotes·notes }

[ANALYSIS-SUMMARY]
{ slim analysis-summary.json — pageBriefs[] (autoEligible 후보 + key headings) }

[INSTRUCTION]
{ 6 paraphrase 중 하나 }
```

### 3.2 학습 출력 (assistant message)
**thinking ON** (≈50%):
```
<think>
augmentation: smoke_heavy / accessibility_qa / P0_only / subset=medium
site: dabang (3 pages)
cluster_distribution: smoke 3, regression 5, e2e 3, deferred 2, auth 2, external 1, content 1
- p017 (테마분양): h1 페인트 baseline 4초 SLA, 첫 단지 헤딩 + 상단 네비
- p011 (뉴스): 카테고리 4 + 감성 분석 마커, cross-page funnel 분양→뉴스
- 회귀: dual auth gate 일관성, lazy paint 8s, 외부 링크 url 변경
</think>
{<minified suite JSON>}
```

**thinking OFF** (≈50%):
```
{<minified suite JSON>}
```

Qwen3 chat_template이 `<think>` 토큰을 자동 처리. 빌더에서 `tokenizer.apply_chat_template(..., enable_thinking=use_thinking)` 호출.

### 3.3 추론 호출 (no-thinking 강제, 빠른 출력)
```python
prompt = tokenizer.apply_chat_template(
    [{"role":"system","content":SYSTEM},
     {"role":"user","content":USER}],
    add_generation_prompt=True,
    enable_thinking=False,   # ← 추론 시 항상 False
)
```

[v2학습계획.md §2.2의 출력 schema](v2학습계획.md) (suiteId / scenarios[] 등) 그대로 유지.

---

## 4. 3대 목표 — 그대로 유지

[v2학습계획.md §1](v2학습계획.md) 그대로:
- ① 서비스 맞춤 (judge ≥ 80%)
- ② 많은 양 (5+ 페이지 서비스 평균 ≥ 30 시나리오)
- ③ 구체성 (validator pass ≥ 95%, qualifiedNodeId 환각 ≤ 1%, 평균 step ≥ 4)

v3에서 추가되는 평가 항목:
- **④ thinking-mode 분리 가용성**: enable_thinking=True (분석용) / False (운영용) 양 모드 모두 ① ③ 충족
- **⑤ 추론 latency**: L40S 단일 GPU에서 시나리오 30개 출력 ≤ 30초 (Gemma 기준 ~150초 대비 5배 단축 목표)

---

## 5. Thinking-Aware 학습 전략 (v3 신규)

### 5.1 mixed-mode 학습 (Qwen 공식 권장)
- 약 50% 데이터에 `<think>...</think>` 블록 포함, 50%는 미포함
- 추론 시 `enable_thinking=False` → thinking 토큰 생성 생략 → latency 단축
- 학습 시 양 모드 분포가 균형있게 들어가야 no-thinking 추론도 robust

### 5.2 thinking 블록 텍스트 합성
**소스**:
- claude `manual` 티어 (88 files): 시나리오별 reasoning을 사이트-레벨로 합쳐 사용
- claude `auto-rich` (456 files): scenario count, cluster 분포 + 페이지 5개 요약을 합성
- `auto-lean` (157 files) 일부: short reasoning + augmentation 메타로 보강
- codex `minimal` (103 files): no-thinking으로만 학습 (reasoning 미생성)

**합성 함수 (v2/scripts/v2_build_sft_jsonl_qwen3.py 안)**:
```python
def build_thinking_block(record):
    aug = record["augmentation"] or {}
    suite = record["suite"]
    scns = suite["scenarios"]
    cat_counts = Counter(s["category"] for s in scns)
    head = (
      f"augmentation: {aug.get('mix')} / {aug.get('suggested_persona')} / "
      f"{aug.get('priority_focus')} / subset={aug.get('subset_size')}\n"
      f"site: {record['site']} (n_scenarios={len(scns)})\n"
      f"cluster_distribution: {dict(cat_counts)}\n"
    )
    sample_lines = []
    seen_pages = set()
    for s in scns:
        page = (s.get('preconditions') or [{}])[0].get('url','')
        key = (page, s.get('category'))
        if key in seen_pages: continue
        seen_pages.add(key)
        r = (s.get('reasoning') or '').strip()[:140]
        if r:
            sample_lines.append(f"- [{s.get('category')}] {s.get('title','')[:40]}: {r}")
        if len(sample_lines) >= 6: break
    return head + "\n".join(sample_lines)
```

### 5.3 티어별 thinking on/off 비율
| 티어 | thinking ON | thinking OFF |
|---|---|---|
| manual    | 100% | 0% |
| auto-rich | 70%  | 30% |
| auto-lean | 30%  | 70% |
| minimal (codex) | 0% | 100% |

→ 전체 ≈ 50/50 분포. random seed 고정.

### 5.4 sampling 권장값
| 모드 | temperature | top_p | top_k | min_p | max_new_tokens |
|---|---|---|---|---|---|
| 학습 (thinking) | n/a | n/a | n/a | n/a | 8192 (think 4K + suite 4K) |
| 추론 no-thinking (운영) | 0.7 | 0.8 | 20 | 0.0 | 6000 (suite only) |
| 추론 thinking (분석/디버깅) | 0.6 | 0.95 | 20 | 0.0 | 12000 |

---

## 6. 학습 데이터 빌더 (`v2/scripts/v2_build_sft_jsonl_qwen3.py` 신규)

### 6.1 입력 → 출력 매핑
- 입력 1: `v2/data/teacher_outputs/{teacher}/{site}/aug{NNN}.json` 의 suite + augmentation
- 입력 2: 같은 site의 `v2/data/services/{site}/site-summary.json` (한 번만 로드)
- 입력 3: `v2/data/teacher_inputs/{site}/aug{NNN}.json` 의 augmented `analysis_summary`
- 입력 4: `v2/docs/contract_compact.md`

출력:
- `v2/data/sft/qwen3-thinking-train.jsonl`
- `v2/data/sft/qwen3-thinking-val.jsonl`
- `v2/data/sft/qwen3-thinking-test.jsonl` (held-out 사이트 4개)
- `v2/data/sft/qwen3-thinking-meta.json` (split 통계, instruction set, version)

### 6.2 압축 정책 (max_seq=24K → 약 80,000 chars)
- **site-summary**: pageGroups·functionalPatterns의 `examples`는 5개로 캡, raw 메타 (`recommendationStrength` 등 weak 신호) 일부 제거. → 평균 7K → 5K chars
- **analysis-summary**: actionCandidates는 `autoScenarioEligible=true` OR `candidateConfidence ≥ 0.7`만, text는 60자 cap. assertionTargets는 `category=heading` + text 있는 것만 10개 이내. 페이지가 50개 넘는 경우 → suite scenarios에 참조된 nodeId의 페이지 + 무작위 5개 stub 처리
- **contract**: 그대로 (~1.5K chars)
- **instruction**: 6 paraphrase 중 1개 (~200 chars)
- **assistant**: 미니파이 JSON, `_comment`/`_covers` 제거, ensure_ascii=False

→ 입력 ~10–18K chars + 출력 ~8–60K chars (시나리오 50개 한계). 합계 24K context 안에 안 들어가는 케이스는 referenced-only 페이지 brief로 한 번 더 압축.

### 6.3 mojibake 정제
```python
def fix_mojibake(s):
    if not s: return s
    if any(c in s for c in 'æíëçãõ'):
        try: return s.encode('latin-1').decode('utf-8')
        except: return s
    return s
```
모든 `text`/`title`/`description`/`reasoning`에 적용.

### 6.4 paraphrase 전략
[v2학습계획.md §6.4 reasoning trace](v2학습계획.md) 정신 유지. 6 instruction × suite당 2 sample → 약 1,600 examples 예상 (24K char budget 안에 ~80% 통과).

### 6.5 split 정책 (사이트 단위)
- **train**: 45 사이트
- **val**: 4 사이트 (eval 매 200 step)
- **test (held-out)**: 3 사이트 (다양한 도메인: 이커머스 1, 메신저 1, 정부/문서 1)
- 페이지/aug 단위 split 절대 금지 — 같은 site 가 양쪽에 들어가면 누설

---

## 7. 학습 spec (Stage A SFT)

### 7.1 환경
- Vertex Custom Job, region `us-central1`, machine `a2-highgpu-1g` (A100 40GB × 1), FLEX_START
- 컨테이너 (Dockerfile.qwen3 기준 actual 핀): pytorch 2.4 + transformers 4.51–4.x + peft 0.13–0.19 + trl 0.11–0.x + bitsandbytes 0.43–0.49 + accelerate 1.x + datasets 2.20–2.x + flash-attn 2.6.3 (prebuilt wheel) + **liger-kernel 0.4+**
- 추가 필수 deps (실패 후 발견):
  - `hf_transfer` — Dockerfile 의 `HF_HUB_ENABLE_HF_TRANSFER=1` 와 짝. 없으면 tokenizer 다운로드 시 ImportError → ValueError
  - `gcsfs` + `fsspec` — `output_dir=gs://...` 직접 사용 시 trainer save 가 fsspec backend 로 GCS write
  - `liger-kernel` — fused chunked cross-entropy. `TrainingArguments(use_liger_kernel=True)` 로 활성화. **A100 40GB 에서 max_seq=24K + Qwen3-8B 학습의 OOM 회피 필수**
- 모델 / output 경로: GCS (job spec에서 결정). 학습 결과 로컬 mirror는 `v2/data/sft/outputs/qwen3-stage-a/` (선택)
- 3-층 preemption 복구:
  1. `scheduling.restartJobOnWorkerRestart: true` (yaml) — transient hardware fault 시 worker 재시작
  2. `train_qwen3_qlora.py --resume_from_checkpoint=auto` — `gsutil ls` 로 latest checkpoint 자동 탐색
  3. `v2/scripts/training/submit_with_auto_requeue.py` — JOB_STATE_FAILED 시 새 잡 자동 submit (max 8 attempts, 5분 polling)

### 7.2 hyperparams (제안)
```yaml
model:
  base: Qwen/Qwen3-8B            # NOT FP8 — FP8 base 는 BitsAndBytesConfig 와 호환 X
  load_in_4bit: true             # QLoRA NF4
  bnb_4bit_compute_dtype: bfloat16
  bnb_4bit_quant_type: nf4
  bnb_4bit_use_double_quant: true
  attn_implementation: flash_attention_2
lora:
  r: 32
  alpha: 64
  dropout: 0.05
  target_modules: [q_proj, k_proj, v_proj, o_proj, gate_proj, up_proj, down_proj]
  modules_to_save: []
training:
  per_device_train_batch_size: 1
  gradient_accumulation_steps: 8        # eff batch 8
  num_train_epochs: 3                   # 2→3 상향: train 2,219 ex × eff batch 8 = 277 step/epoch × 3 = ~830 step
  learning_rate: 2e-4
  lr_scheduler_type: cosine
  warmup_ratio: 0.03
  weight_decay: 0.01
  max_grad_norm: 1.0
  bf16: true
  gradient_checkpointing: true
  gradient_checkpointing_kwargs: {use_reentrant: false}
  use_liger_kernel: true   # fused chunked CE — A100 40GB OOM 회피 (R4)
  max_seq_length: 24576
  packing: false                       # JSON 출력 학습은 packing 위험
  logging_steps: 5
  save_strategy: steps
  save_steps: 100                      # 200→100 상향: 더 자주 best 후보 저장
  eval_strategy: steps
  eval_steps: 100                      # 200→100 상향
  load_best_model_at_end: true
  metric_for_best_model: composite_score   # eval_loss 대신 v2학습계획.md §7.4 종합 점수
```

### 7.3 종합 점수 (v2학습계획.md §7.4 그대로)
```python
score = (
    0.40 * validator_pass_rate
    + 0.20 * min(scenario_count_avg / 30, 1.0)
    + 0.20 * cluster_coverage
    + 0.10 * step_type_entropy_normalized
    + 0.10 * (1 - nodeid_hallucination_rate)
)
```
v3에서는 thinking on/off 양 모드 모두에서 산정해서 평균을 best 저장 기준으로 사용.

### 7.4 Stage 1 chain (선택)
v2 legacy SFT (`v2/data/seed/v1_legacy_qa_stage{2,3}/*.jsonl`)을 Stage 0로 먼저 학습 후, v3 Stage A 위에 chain 가능.
- 단, base + LoRA 두 단계 적층은 vLLM 서빙 시 LoRA 슬롯 1개로 제한 → Stage 0 LoRA를 base에 merge 후 사용 필요. 비용 큼 → **단일 Stage A 우선** 권장. legacy 데이터는 Stage A에 합쳐 학습 (no-thinking 모드로 추가).

---

## 8. RFT / DPO (Stage B / C — 선택)

[v2학습계획.md §7.3 학습 단계](v2학습계획.md) 구조 그대로 v3에도 적용.

### 8.1 Stage B — RFT (round 1, 2)
- Stage A 모델로 N=8 후보 샘플링 (no-thinking 모드, T=0.8/0.9/1.0)
- 후보별 종합 점수 (validator + count + cluster coverage) 계산
- best-of-N으로 새 SFT 데이터 생성 → 1 epoch 추가 학습
- 출력: `v2/data/rft/qwen3-rft-r{N}.jsonl` + `v2/data/sft/outputs/qwen3-stage-b/`
- 정체 시 round 2 중단

### 8.2 Stage C — DPO (chosen vs rejected)
- 같은 입력에 대해 종합 점수 차이가 큰 (chosen high - rejected low) 페어 ~2K 빌드
- 출력: `v2/data/dpo/qwen3-dpo-pairs.jsonl` + `v2/data/sft/outputs/qwen3-stage-c/`
- DPO LR=5e-6, 1~2 epoch

### 8.3 v3 RFT/DPO 가/부 결정 — 품질 floor 추가

**RFT 효과는 Stage A 가 어느 정도 base 성능을 확보했을 때만**. base 가 형편없으면 RFT 는
"본인 데이터로 본인 강화" 라 noise/reward hacking 만 증폭. 따라서 trigger 조건에 품질 floor:

| Stage A 결과 | 다음 단계 |
|---|---|
| 합격선 10항목 중 **8 이상** 통과 | RFT/DPO 둘 다 **선택사항**. cluster 다양성 / cross-page e2e 부족하면 DPO 만 |
| 합격선 **5~7 항목 통과** AND `validator_pass ≥ 80%` AND `nodeid_hallucination ≤ 5%` | **RFT round 1 진행** (품질 floor 통과) |
| 합격선 4항목 이하 OR `validator_pass < 80%` OR `nodeid_hallucination > 5%` | **RFT 금지**. 데이터 보강부터: codex 미완료 542 처리, manual 시나리오 추가 빌드, augment 정책 재검토 |

DPO 는 cluster 다양성 / cross-page e2e 비율이 부족할 때만. `v2/data/dpo/qwen3-dpo-pairs.jsonl`
(780 페어) 그대로 사용 가능. RFT 와 무관하게 Stage A 직후 적용 가능.

---

## 9. vLLM 추론 (L40S 48GB)

### 9.1 서빙 명령
**LoRA adapter 방식 (반복 실험용)**:
```bash
# base 는 학습과 동일한 Qwen3-8B (non-FP8). vLLM 의 dynamic FP8 양자화로 메모리 절감.
vllm serve Qwen/Qwen3-8B \
  --enable-lora \
  --lora-modules qa_lora=v2/data/sft/outputs/qwen3-stage-a/adapter \
  --max-model-len 32768 \
  --quantization fp8 \
  --dtype bfloat16 \
  --gpu-memory-utilization 0.92 \
  --max-num-seqs 16
```

**Merged FP8 방식 (운영)**:
```bash
# 학습 직후 LoRA를 base에 merge → FP8 양자화(별도) → vLLM에 로드
vllm serve v2/data/sft/outputs/qwen3-merged-fp8 \
  --max-model-len 32768 \
  --quantization fp8 \
  --gpu-memory-utilization 0.92
```

### 9.2 메모리 추정 (L40S 48GB)
- Qwen3-8B base bf16 ≈ 16GB → vLLM dynamic FP8 양자화 시 ≈ 9GB
- 32K context KV cache (max 16 seqs, FP8 KV) ≈ 22GB
- 활성값 / 안전 마진 ≈ 17GB
- → 동시 16 요청 처리 가능 (FP8 양자화 가정)

### 9.3 호출 예시 (OpenAI-compat)
```python
from openai import OpenAI
client = OpenAI(base_url="http://localhost:8000/v1", api_key="dummy")

# 추론 게이트웨이가 raw 2 파일을 받아 학습 시 압축 정책 동일 적용
site_compact = compact_site_summary(site_summary_raw)
analysis_compact = compact_analysis_summary(analysis_summary_raw, max_chars=80000)

resp = client.chat.completions.create(
    model="qa_lora",
    messages=[
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content":
            "[CONTRACT]\n" + contract +
            "\n\n[SITE-SUMMARY]\n" + json.dumps(site_compact, ensure_ascii=False) +
            "\n\n[ANALYSIS-SUMMARY]\n" + json.dumps(analysis_compact, ensure_ascii=False) +
            "\n\n[INSTRUCTION]\n" + DEFAULT_INSTRUCTION
        },
    ],
    extra_body={
        "chat_template_kwargs": {"enable_thinking": False},
        # 옵션: vLLM guided decoding으로 contract 화이트리스트 강제
        # "guided_json": SUITE_SCHEMA,
    },
    temperature=0.7, top_p=0.8, max_tokens=6000,
)
```

### 9.4 추론 latency 목표 (L40S)
| 단계 | 목표 |
|---|---|
| TTFT (time to first token) | ≤ 500ms |
| 시나리오 30개 출력 throughput | ≥ 50 scenarios/sec |
| 입력 18K + 출력 6K 토큰 한 번 호출 | ≤ 30초 |
| Gemma Stage 3 merged_model 대비 | **5배 단축** |

---

## 10. 평가 (held-out test)

### 10.1 자동 지표 (test 사이트 3개)
[v2학습계획.md §9 합격선 10항목](v2학습계획.md) 그대로 + v3 추가:

| # | 항목 | 목표 |
|---|---|---|
| 1–10 | v2학습계획.md §9 그대로 | (변경 없음) |
| 11 | thinking-on/off 양 모드 schema pass rate 차이 | ≤ 5%p |
| 12 | mojibake 출력 발생율 | 0% |
| 13 | L40S latency (시나리오 30개) | ≤ 30초 |

### 10.2 평가 코드
`v2/scripts/v2_eval_runner_qwen3.py`:
- input: held-out 사이트 raw 2-파일 + v2/docs/contract_compact.md
- 추론: vLLM endpoint 호출 (no-thinking 모드)
- 검증: `v2_validate_suite.py` 통과 + 종합 점수 산출
- 출력: `v2/data/eval/qwen3-stage-{a,b,c}-results.json`
- 비교: thinking on vs off 두 모드 모두 측정

---

## 11. 단계별 작업 순서

[v2학습계획.md §11 Phase 0~5](v2학습계획.md) 중 Phase 0/1은 **완료**. Phase 2부터 v3 분기.

### Phase 1.5 — vLLM + FP8 + LoRA 호환성 사전 검증 (반나절)
**Phase 2 시작 전 필수.** 학습 직후 "vLLM 에 LoRA attach 가 안 되면 어쩌지" 라는 fundamental risk 차단.
1. `v2/scripts/v2_vllm_smoke_test.py` 5단계 검증 (이미 작성)
   - STEP 1: Qwen3-8B base vLLM serve (with `--quantization fp8` dynamic)
   - STEP 2: 더미 random LoRA 어댑터 생성 (학습 없이 init only)
   - STEP 3: vllm `--enable-lora` attach
   - STEP 4: `chat_template_kwargs.enable_thinking=False` 동작
   - STEP 5: 32K context 안에서 60K chars 입력 호출
2. 실패 시 fallback (script 안에 명시):
   - LoRA attach 실패 → BF16 비양자화 base 로 변경
   - chat_template_kwargs 미지원 → vllm ≥ 0.6.4 업그레이드
   - 32K OOM → max_model_len 16K + 학습 max_seq 16K 동기화

### Phase 2 — v3 SFT 데이터 빌드 (완료)
1. ✅ `v2/scripts/v2_build_sft_jsonl_qwen3.py` 작성 (paraphrase ×4)
   - 입력 압축, mojibake 정제, mixed-mode thinking, augmentation [POLICY] 노출, sample weight, site-단위 split
   - 공유 모듈 `v2/scripts/v2_compact_inputs.py` 분리 (추론 게이트웨이도 import)
2. ✅ 산출: `v2/data/sft/qwen3-thinking-{train,val,test}.jsonl` + `meta.json` (train 2,219 / val 332 / test 444)
3. (선택) 입력 압축 결과를 `v2/data/sft/sample-prompts/{site}.txt` 5개로 sanity check

### Phase 3 — Stage A SFT (1일)
4. Vertex container + `vertex_jobs/qwen3_stage_a_job.yaml` 작성 (GCS 업로드 포함)
5. 학습 launch (eff batch 8, max_seq 24K, 2 epochs)
6. 종합 점수 best checkpoint 선정 → `v2/data/sft/outputs/qwen3-stage-a/adapter`

### Phase 4 — Stage A 평가 + (선택) RFT (2~3일)
7. `v2/scripts/v2_eval_runner_qwen3.py` 작성, vLLM 로컬 + L40S 측정
8. 합격선 10/13항목 점검
9. 7개 미만 시 Stage B (RFT) round 1 수행
   - `v2/scripts/v2_rft_runner_qwen3.py` 작성 (best-of-N + 종합 점수)
   - 출력: `v2/data/rft/qwen3-rft-r1.jsonl`, `v2/data/sft/outputs/qwen3-stage-b/`

### Phase 5 — (선택) DPO + 운영 빌드 (1~2일)
10. cluster 다양성 / e2e 비율 부족 시 Stage C (DPO)
   - `v2/scripts/v2_dpo_pair_builder.py` 작성
   - 출력: `v2/data/dpo/qwen3-dpo-pairs.jsonl`, `v2/data/sft/outputs/qwen3-stage-c/`
11. 최종 LoRA → base merge → FP8 재양자화 → `v2/data/sft/outputs/qwen3-merged-fp8/`

### Phase 6 — 배포 + 운영 (1일)
12. vLLM serving 스펙 (L40S 48GB) 확정
13. 추론 게이트웨이에 입력 compactor 배포 (학습 빌더와 동일 정책)
14. smoke 테스트 3 사이트 (test set) → schema/coverage/latency 측정 + Gemma Stage 3와 비교

---

## 12. 위험 / 완화 (v3 추가분)

[v2학습계획.md §10 위험표](v2학습계획.md) 그대로 + v3 신규:

| 위험 | 영향 | 완화 |
|---|---|---|
| ~~FP8 base + QLoRA NF4 호환성~~ | ~~학습 자체 불가~~ | **2026-05-04 발생 → base 를 non-FP8 (`Qwen/Qwen3-8B`) 로 정정. 해결.** |
| FP8 base + LoRA + vLLM 호환성 (추론) | 추론 자체 불가 | Stage A 학습 직후 vLLM 스모크 테스트. 학습은 bf16 base, 추론은 vLLM dynamic FP8 양자화. 안 되면 bf16 그대로 서빙 (메모리 더 씀) |
| 24K context도 일부 사이트 입력 over | 학습 데이터 일부 누락 | referenced-only 페이지 stub + char 80K hard cap + skip 통계 meta에 기록 |
| Qwen3 chat_template `enable_thinking` flag (vLLM 버전) | thinking 못 끄면 latency 폭증 | vLLM ≥ 0.6.4 사용. extra_body의 chat_template_kwargs 동작 확인 |
| LoRA target_modules 이름 (Qwen3 ≠ Gemma) | LoRA 적용 안 됨 | 학습 전 model.print()로 layer 이름 확인. Qwen3는 `q_proj, k_proj, v_proj, o_proj, gate_proj, up_proj, down_proj` 단일 분기 구조 |
| 22K 시나리오는 Qwen3-8B에 비해 작은 데이터 | overfitting | epochs 2 cap, eval_steps 200, 종합 점수로 early stop |
| codex 미완료 542 input | 데이터 양 30% 손실 | v3 Stage A 학습 직후 codex/claude 추가 batch (또는 Stage B에서 자체 생성으로 대체) |
| mojibake 학습 인쇄 | 출력에 깨진 한글 | 빌더 정제 + held-out 평가에서 mojibake detector 동작 |

---

## 13. 빌드 / 런타임 incident log (2026-05-04)

학습 launch 과정에서 발견·수정한 이슈들. 미래 재배포 시 회귀 방지용.

### 13.1 컨테이너 빌드 단계
| # | 증상 | 원인 | 수정 |
|---|---|---|---|
| B1 | `flash-attn==2.6.3` build 실패: `ModuleNotFoundError: No module named 'torch'` | flash-attn `setup.py` 가 build 시 torch 를 import 하는데 PEP 517 isolated build env 에는 torch 가 없음 | requirements.txt 에서 flash-attn 제거 → Dockerfile 의 별도 RUN 단계에서 prebuilt wheel 직접 설치: `https://github.com/Dao-AILab/flash-attention/releases/download/v2.6.3/flash_attn-2.6.3+cu123torch2.4cxx11abiFALSE-cp310-cp310-linux_x86_64.whl` |
| B2 | requirements.txt 의 `>=` 가 transformers 5.7 / huggingface-hub 1.13 / trl 1.3 / datasets 4.8 같은 major bump 을 끌어옴 | upper bound 부재. peft 0.13 호환을 가정한 코드가 깨질 위험 | upper bound 추가: `transformers>=4.51,<5`, `peft>=0.13,<0.20`, `trl>=0.11,<1.0`, `datasets>=2.20,<3.0`, `safetensors>=0.4.5,<0.6`, `huggingface-hub>=0.25,<1.0`, `bitsandbytes>=0.43,<0.50`, `accelerate>=1.0,<2.0` |

### 13.2 런타임 단계 (컨테이너 내부 학습 스크립트)
| # | 증상 | 원인 | 수정 |
|---|---|---|---|
| R1 | `ValueError: Fast download using 'hf_transfer' is enabled but 'hf_transfer' package is not available` (tokenizer 다운로드 단계, exit 1, 31s) | Dockerfile env 에 `HF_HUB_ENABLE_HF_TRANSFER=1` 설정해 두고 `hf_transfer` 패키지 미설치 | requirements.txt 에 `hf-transfer>=0.1.6,<1.0` 추가 |
| R2 | `output_dir=gs://...` 직접 사용 시 trainer.save_model 가 GCS write 실패 가능성 (선제 수정) | transformers ≥ 4.50 의 fsspec backend 가 `gcsfs` 패키지를 요구 | requirements.txt 에 `gcsfs>=2024.6,<2026.0` + `fsspec>=2024.6,<2026.0` 추가 |
| R3 | `ValueError: The model is quantized with FineGrainedFP8Config but you are passing a BitsAndBytesConfig` (모델 로드 단계, exit 1, 1s, **8 attempts 모두 동일 실패**) | base `Qwen/Qwen3-8B-FP8` 가 이미 FP8 prequantized 모델. 그 위에 NF4 BitsAndBytesConfig 추가는 transformers 가 명시적으로 차단 (`merge_quantization_configs` 단계) | yaml 의 `--model_name_or_path` 를 `Qwen/Qwen3-8B` (non-FP8 bf16) 로 정정. FP8 가속은 vLLM 추론 단계의 dynamic 양자화 (`--quantization fp8`) 로 이전 |
| R4 | `torch.OutOfMemoryError: CUDA out of memory. Tried to allocate 11.11 GiB. GPU 0 has 39.39 GiB of which 1.11 GiB is free.` (첫 forward step의 `cross_entropy_loss` 단계에서 발생) | `max_seq_length=24576` × `vocab=151,936` × fp32 (PyTorch CE 자동 upcast) → logits 텐서만 ~14GB. NF4 4-bit 모델 ~5GB + activations + flash-attn workspace 합쳐 A100 40GB 한계 초과 | requirements.txt 에 `liger-kernel>=0.4,<1.0` 추가, train script 의 `TrainingArguments(use_liger_kernel=True)` 로 fused chunked CE 활성화. logits 텐서 한 번에 안 만들고 chunked 계산 → CE 단계 메모리 ~14GB → ~1GB. max_seq=24576 유지 가능 (truncation 없음) |

### 13.3 인프라 / 오케스트레이션 단계
| # | 증상 | 원인 | 수정 |
|---|---|---|---|
| O1 | `submit_with_auto_requeue.py` 가 `FileNotFoundError: [WinError 2]` 로 즉시 죽음 (Windows 로컬에서 wrapper 실행 시) | Windows 에서 `gcloud` / `gsutil` 은 `.cmd` 래퍼 → `subprocess.run([...], shell=False)` 가 PATH 에서 직접 못 찾음 | wrapper 상단에 `GCLOUD = shutil.which("gcloud") or "gcloud"` / `GSUTIL = shutil.which("gsutil") or "gsutil"` 추가, 모든 subprocess 호출에서 string literal 대신 GCLOUD/GSUTIL 사용 |
| O2 | wrapper 가 non-preemption failure 도 무한 retry → R3 같은 본질적 호환성 에러를 8번 반복 (Vertex 비용 손실) | `is_preemption_failure()` 체크 후 preemption 아니어도 retry 정책 (저자 의도: 짧은 transient 도 잡기). 그러나 같은 에러가 2번 연속 발생하면 의미 없음 | 향후 개선 대상: 같은 `error.message` 가 N 회 반복되면 abort (TODO). 당장은 수동 kill + yaml/code fix 후 재실행 |

### 13.4 .gcloudignore 효과
- whitelist 방식 (`*` + `!path` 패턴) 으로 24GB 작업 디렉토리 → 7 files / ~70 KiB 빌드 컨텍스트로 축소
- 핵심 파일만 포함: `v2/scripts/training/{train_qwen3_qlora.py, Dockerfile.qwen3, requirements.txt, submit_with_auto_requeue.py}` + `v2/scripts/{v2_compact_inputs.py, v2_validate_suite.py}` + `.gcloudignore`

---

## 13. 즉시 다음 작업

1. ✅ ~~`v2/scripts/v2_build_sft_jsonl_qwen3.py` 작성~~ — 완료 (paraphrase ×4 적용)
2. ✅ ~~dryrun: 토큰 분포 + paraphrase 후 train/val/test 사이즈~~ — train 2,219 / val 332 / test 444
3. **Phase 1.5 실행** — `python v2/scripts/v2_vllm_smoke_test.py --dry-run` 으로 절차 확인 → GPU 환경 확보 시 실제 5단계 실행
4. Vertex container 이미지 구성 (transformers 4.45+ / flash-attn 2.6 / bitsandbytes 0.43 / trl 0.11 / peft 0.13 / vLLM 0.6.4 클라이언트)
5. `vertex_jobs/qwen3_stage_a_job.yaml` 작성 (config는 §7.2 그대로 — epochs 3, save_steps 100)

---
**문서 v3-qwen3-finetuning-plan.md / v2/docs/ / 작성일 2026-05-02**
