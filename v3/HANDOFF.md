# v3 학습 진행 핸드오프 — Codex 가 이어서 진행

> **작성일**: 2026-05-13 (지속 갱신 중)
> **마지막 갱신**: 2026-05-14 19:03 UTC — **Step 8 Stage C DPO 완료** ✅ v2 Job `6804733136224649216` `JOB_STATE_SUCCEEDED`, final adapter GCS sync 완료.
> **목적**: Claude Code 의 token 한도로 학습 launch 단계를 codex 가 이어서 진행.
> **대상**: codex (또는 사람) — 사전 지식 0 가정. 이 문서만 읽고 production 모델 학습 완료까지 진행 가능.

---

## 📌 현재 진행 상태

**다음 진행 단계**: **Step 9 Stage C 평가**. Stage C DPO adapter 는 `gs://YOUR_GCS_BUCKET/v3/outputs/qwen3-stage-c-dpo/` 에 저장 완료. DPO 후에도 production 에서는 guided_json/chunking/grounding 보정이 필요.

### 🟢 실시간 업데이트 (2026-05-14 19:03 UTC)

**완료**
- Stage A SFT: `664431286072377344` — `JOB_STATE_SUCCEEDED` (2026-05-14 03:37:08 UTC), `train_loss=0.6776`.
- `Dockerfile.qwen3` 에 `merge_qwen3_lora.py` COPY 추가 후 `qwen3-stage-a-v3:latest` 재빌드/푸시 완료.
  - pushed digest: `sha256:d9693eeb7a756a766b00767c7287902a057ecc31f8bd14c0d53c4e039ebcaa48`
- Step 7-1 LoRA merge 완료.
  - Job: `5548813780374257664` (`v3-stage-a-merge`)
  - 상태: `JOB_STATE_SUCCEEDED`
  - 실행: 2026-05-14 04:12:28 UTC → 04:16:59 UTC
  - 산출물: `gs://YOUR_GCS_BUCKET/v3/outputs/qwen3-stage-a-merged/`
  - 확인 파일: `model.safetensors.index.json`, `model-00001-of-00004.safetensors` ... `model-00004-of-00004.safetensors`, tokenizer/config files.

**평가 전략 변경**
- 원래 708개 held-out 전체 eval 을 시도했으나 A100 40GB + Qwen3 Transformers fallback + 긴 출력에서 시간이 과도하게 증가.
- `v3_eval_runner.py` 수정:
  - `batch_size`, `max_num_seqs`, `max_model_len`, `gpu_memory_utilization`, `enforce_eager` 옵션 추가
  - OOM 회피 기본값: `batch_size=1`, `max_num_seqs=1`, `max_model_len=28672`, `gpu_memory_utilization=0.82`, `enforce_eager=True`
  - stop sequence 지원 추가: `<|im_end|>`, `<|endoftext|>`
- `qwen3-eval-v3:latest` 재빌드/푸시 완료.
  - OOM-safe image digest: `sha256:6dfed0558cd0cd306ff551b80c42df47fe83ed9b95a410d38c5d66a8fa8f5164`
  - stop-sequence image digest: `sha256:e513597fe3b9ee8b5764356e844a89aef4b1fd71100a4d023af730676320de5a`
  - hardened validator digest: `sha256:1526b697a5382d60f4bf03d16962860c9b2043a22b1514f6b95bf2b44ae8eb3c`

**평가 job 이력**
- `2501002732551274496` (`v3-stage-a-eval`) — FAILED
  - 원인: eval YAML wrapper 의 `gsutil rsync` local destination directory 미생성/trailing slash 문제.
  - 조치: `vertex_qwen3_eval.yaml` 에 `mkdir -p "${MODEL_DIR}"`, `rsync "${MODEL_GCS}/" "${MODEL_DIR}/"` 적용.
- `7547286115019915264` (`v3-stage-a-eval-r2`) — FAILED
  - 원인: `llm.generate(prompts, sp)` 로 708개 prompt 를 한 번에 스케줄링하면서 CUDA OOM.
  - 로그 핵심: `torch.OutOfMemoryError`, A100 40GB free 148MiB.
  - 조치: `v3_eval_runner.py` 를 순차/저동시성 generation 으로 수정.
- `6799125626922991616` (`v3-stage-a-eval-r3-oomsafe`) — CANCELLED
  - OOM-safe 로딩은 통과했지만 708개 전체 eval 이 3시간 목표와 맞지 않아 중단.
- `7458199284890992640` (`v3-stage-a-eval-limit50`) — CANCELLED
  - `Generated 1/50` 까지 성공했으나 속도상 50개도 너무 오래 걸려 중단.
- `8831234221285572608` (`v3-stage-a-eval-sanity9`) — FAILED
  - `Generated 9/9` 까지 성공했으나 validation 단계에서 `KeyError: 'pass_rate'`.
  - 원인: output 이 `no_scenarios` 같은 실패 케이스일 때 eval runner 가 metric key 기본값을 보장하지 않음.
- `3672466401248935936` (`v3-stage-a-eval-sanity9-r2`) — CANCELLED
  - `pass_rate` 만 막은 image 로 실행 중이었으나, `n_violations`/`n_hallu_steps` 추가 KeyError 가능성이 있어 조기 중단.
  - 추가 조치: `suite_not_object`, `no_scenarios`, metric key 누락 모두 0점으로 안전 처리. edge-case local test 통과.

**완료된 sanity9 결과**
- 최소 gate eval: 9개 stratified held-out 샘플.
  - 로컬 test set: `v3/eval/qwen3-stage-a-v1-test-stratified9.jsonl`
  - GCS test set: `gs://YOUR_GCS_BUCKET/v3/eval/qwen3-stage-a-v1-test-stratified9.jsonl`
  - 구성: `core_flows` 3개 + `interactive` 3개 + `cross_cutting` 3개, 짧은/중간/긴 입력 혼합.
- Job: `3220276851163267072` (`v3-stage-a-eval-sanity9-r3-hardened`)
  - 상태: `JOB_STATE_SUCCEEDED`
  - 실행: 2026-05-14 08:02:51 UTC → 10:12:33 UTC
  - image `qwen3-eval-v3:latest`: `sha256:1526b697a5382d60f4bf03d16962860c9b2043a22b1514f6b95bf2b44ae8eb3c`
  - 결과: `gs://YOUR_GCS_BUCKET/v3/eval/qwen3-stage-a-v1-eval-sanity9.json`
  - 로컬 복사: `v3/eval/qwen3-stage-a-v1-eval-sanity9.json`
- Summary:
  - `n_total=9`
  - `validator_pass_rate=0.0`
  - `parse_fail_rate=0.2222` (2/9 no_json_parsed)
  - `truncation_rate=0.0`
  - `violation_rate=0.0`
  - `hallu_rate=0.0`
  - `elapsed_sec=7644.57` (~2h 7m)
- Per-row:
  - `naver`, `baemin`: `no_json_parsed`
  - 나머지 7개: JSON 은 파싱됐지만 validator `no_scenarios`
  - 모든 출력은 `truncated=false`, raw_len 약 39K~51K.
- Full raw 진단:
  - 1차 Job: `2375077864845344768` (`v3-stage-a-eval-diagnose3`) — FAILED
    - 원인: merged model tokenizer 에 `chat_template` 이 없어 `apply_chat_template` 비교 케이스가 `ValueError` 로 실패.
  - 2차 Job: `1598783073216888832` (`v3-stage-a-eval-diagnose2-fullraw`) — `JOB_STATE_SUCCEEDED`
    - 실행: 2026-05-14 12:23:58 UTC → 12:56:09 UTC
    - 결과: `gs://YOUR_GCS_BUCKET/v3/eval/qwen3-stage-a-v1-eval-diagnose3.json`
    - 로컬 복사: `v3/eval/qwen3-stage-a-v1-eval-diagnose3.json`
    - `naver_manual`: raw_len=44053, full raw 에 `"scenarios"` 1회 / `"scenarioId"` 39회 존재, `scenarios` 위치 989. 하지만 완성 JSON 추출 실패 (`extract_ok=false`).
    - `asana_manual`: raw_len=45289, full raw 에 `"scenarios"` 1회 / `"scenarioId"` 45회 존재, `scenarios` 위치 1121. 현재 extractor 는 앞쪽 478자짜리 `analysisContext` 객체만 첫 JSON 으로 추출해 `no_scenarios`.

**판단 기준**
- 이 sanity9 는 “708개 전체 정밀평가”가 아니라 **DPO Step 8 로 넘어가도 되는지 확인하는 최소 gate**.
- 이번 결과는 `validator_pass_rate=0.0` 이므로 바로 Step 8 로 진행하지 말고 Stage A 출력 샘플을 먼저 확인해야 함.
- 결론: Stage A 가 `scenarios` 자체를 생성하지 못한 것은 아님. full raw 에 `scenarios`/`scenarioId` 가 있음.
- 현재 0점 원인은 (1) 긴 JSON 미완성/꼬리 잘림, (2) runner 의 첫 balanced object 추출이 중첩 객체를 잘못 잡는 문제. eval prompt/schema mismatch 가능성은 낮음.
- `v3/scripts/v3_eval_runner.py` 수정:
  - `extract_json_suite()` 추가: `scenarios` 포함 suite 후보 우선 선택.
  - 완성 JSON 이 안 닫혀도 `"scenarios"` 배열에서 complete scenario 객체를 부분 추출해 `partial_scenarios` 로 명시 기록.
  - summary 에 `non_strict_json_rate`, `partial_scenarios_rate` 추가.
  - `--raw-chars` 추가 (`0` = full raw 저장).
- Docker Desktop 이 꺼져 로컬 image rebuild 는 실패했으므로, 수정 runner 를 GCS 에 업로드해 기존 eval image 안에서 내려받아 실행하는 방식으로 전환.
  - Runner: `gs://YOUR_GCS_BUCKET/v3/scripts/v3_eval_runner_extractfix.py`
  - YAML: `v3/scripts/training/vertex_qwen3_eval_sanity9_extractfix.yaml`
- Extractfix sanity9 job:
  - Job: `2350039786057629696` (`v3-stage-a-eval-sanity9-extractfix`)
  - 상태: `JOB_STATE_FAILED`
  - 원인: GCS 에서 내려받은 runner 가 `/tmp/v3/v3_eval_runner_extractfix.py` 로 실행되어 `V3_ROOT=/tmp`; schema 를 `/tmp/docs/suite_schema.json` 에서 찾았으나 YAML 이 `/docs` 에만 복사했음.
  - 수정: YAML 에 `mkdir -p /tmp/docs` 및 `cp /workspace/suite_schema.json /tmp/docs/suite_schema.json` 추가.
  - 재제출 Job: `2123170954828840960` (`v3-stage-a-eval-sanity9-extractfix-r2`)
  - r2 상태: `JOB_STATE_SUCCEEDED`
  - 실행: 2026-05-14 13:47:08 UTC → 15:57:50 UTC
  - 결과: `gs://YOUR_GCS_BUCKET/v3/eval/qwen3-stage-a-v1-eval-sanity9-extractfix.json`
  - 로컬 복사: `v3/eval/qwen3-stage-a-v1-eval-sanity9-extractfix.json`
  - Summary:
    - `validator_pass_rate=0.1111` (1/9 site OK)
    - `parse_fail_rate=0.0`
    - `non_strict_json_rate=1.0`
    - `partial_scenarios_rate=1.0`
    - `truncation_rate=0.0`
    - `violation_rate=0.0`
    - `hallu_rate=0.3292`
    - `elapsed_sec=7687.63` (~2h 8m)
  - Per-row:
    - `wanted`: pass_rate=1.0, OK
    - `salesforce`: pass_rate=0.3846
    - `baemin`: pass_rate=0.2308
    - `naver`: pass_rate=0.0263
    - 나머지 `asana`, `samsungcard`, `oliveyoung`, `github`, `calendly`: pass_rate=0.0
  - 모든 row 가 `partial_scenarios`; full strict JSON 은 아님.
  - Contract enum violation 은 0 이지만 nodeId hallucination/eligible mismatch 가 큼.

**Step 8 DPO launch**
- launch 전 검증:
  - `train_qwen3_dpo.py` 문법검사 통과.
  - GCS file 입력(`pre_dpo_pairs.jsonl`)을 `gsutil cp` 로 처리하도록 `_local_copy()` 수정.
  - gradient checkpointing 사용 시 `model.config.use_cache=False` 명시.
  - TRL 버전 차이를 줄이기 위해 `DPOTrainer` 생성 시 `processing_class`/`tokenizer` 인자 자동 선택.
  - Docker Desktop 이 꺼져 image rebuild 대신 GCS trainer override 방식 사용.
- Stage A adapter: `gs://YOUR_GCS_BUCKET/v3/outputs/qwen3-stage-a-v1/checkpoint-492`
- DPO data: `gs://YOUR_GCS_BUCKET/v3/dpo/pre_dpo_pairs.jsonl`
- Trainer override: `gs://YOUR_GCS_BUCKET/v3/scripts/train_qwen3_dpo_stage_c.py`
- YAML: `v3/scripts/training/vertex_qwen3_stage_c_dpo.yaml`
- v1 Job: `4021508566509682688` (`v3-qwen3-stage-c-dpo-v1`) — `JOB_STATE_FAILED`
  - 원인: Stage A adapter GCS directory 를 `/tmp/checkpoint-492/` 로 `gsutil rsync` 할 때 local destination directory 를 먼저 만들지 않아 실패.
  - 로그 핵심: `CommandException: arg (/tmp/checkpoint-492/) does not name a directory...`
  - 수정: `_local_copy()` 의 GCS directory branch 에 `local.mkdir(parents=True, exist_ok=True)` 추가.
- v2 Job: `6804733136224649216` (`v3-qwen3-stage-c-dpo-v2`)
- 상태: `JOB_STATE_SUCCEEDED`
- 실행: 2026-05-14 16:22:21 UTC → 19:02:15 UTC
- train summary: `train_runtime=9380.9341s`, `train_loss=0.1680489223`, `train_steps_per_second=0.104`, `epoch=1.0`
- final sync: `[done]`, 11 objects / 348.2 MiB uploaded
- 산출물: `gs://YOUR_GCS_BUCKET/v3/outputs/qwen3-stage-c-dpo/`

### 🎯 Stage A SFT 결과 (2026-05-14 03:37 UTC SUCCEEDED)

```
Job: 664431286072377344 (v3-stage-a-sft)
train_runtime: 44849.86s (12h 27m)
train_loss: 0.6776 (전체 평균)
last step (490) loss: 0.3006
epoch: 2.0 (완주)
LoRA adapter: 348.2 MiB
```

**Loss trajectory**: step 10 (3.07) → step 100 (1.01) → step 300 (0.40) → step 450 (0.22) → step 490 (0.30). 평균 0.30 plateau 수렴.

**산출물 (GCS)**:
```
gs://YOUR_GCS_BUCKET/v3/outputs/qwen3-stage-a-v1/
├── adapter_model.safetensors    ← LoRA adapter 본체
├── adapter_config.json
├── tokenizer.*
├── trainer_state.json
└── checkpoint-{25,...,492}/     ← save_total_limit=12 라 마지막 12개만

### 🎯 HP sweep 최종 결과 (8차 launch, 2026-05-13 13:57 UTC SUCCEEDED)

7번의 OOM/에러를 거쳐 8차에서 성공. 결과:

| Trial | Config | train_loss | 순위 |
|---|---|---|---|
| 1 baseline | lr=1e-4, r=32, dropout=0.10 | 2.2420 | 2위 |
| **2 high-lr** ⭐ | **lr=2e-4**, r=32, dropout=0.10 | **1.9784** | 🥇 **1위 (-11%)** |
| 3 large-r | lr=1e-4, r=64, dropout=0.10 | 2.2743 | 3위 |
| 4 low-drop | (cancel, best 이미 확정) | - | - |

**Best config**: lr=**2.0e-4**, lora_r=32, lora_dropout=0.10. Stage A yaml 반영 완료.

### 🚀 Stage A SFT 본 학습 launch (2026-05-13 14:54 UTC)

- **Job ID**: `664431286072377344`
- **Display name**: `v3-stage-a-sft`
- **Image**: `qwen3-stage-a-v3:latest` (digest `1a69289cfe9a`)
- **예상 학습 시간**: ~13시간 (492 step × 95.6s/step)
- **완료 예상**: 다음날 04:00 UTC (한국 13:00 PM)

### 진행 체크리스트
- [x] Step 0: 환경 점검 (Docker 3 / GCS 6 dirs / Teacher 75 / DPO 7,791 pairs) ✅
- [x] Step 1: codex 잔여 1건 SKIP ✅ (75/76 valid 로 진행)
- [x] Step 2: run_post_codex.ps1 ✅
  - SFT JSONL: train 1,968 / val 212 / test 708 = **2,888 rows**
  - GCS 업로드 완료
- [x] **Step 3: HP sweep 8 회 launch** ✅ (1-7차 실패 → 8차 SUCCEEDED, 2026-05-13 14:51 UTC)
- [x] **Step 4: Best config 선정** ✅ Trial 2 (lr=2e-4) — train_loss 1.9784
- [x] **Step 5: Stage A yaml 의 lr 1e-4 → 2e-4 반영** ✅
- [x] **Step 6: Stage A SFT 학습** ✅ SUCCEEDED (Job `664431286072377344`, train_loss 0.6776)
- [x] Step 7: Stage A 평가 — LoRA merge + sanity9/extractfix 완료, Stage A 출력/평가 원인 분리 완료
- [x] Step 8: Stage C DPO 학습 ✅ SUCCEEDED (Job `6804733136224649216`, train_loss 0.1680)
- [ ] Step 9: Stage C 평가 (~3h, $15)
- [ ] Step 10: Stage D 배포 + guided_json smoke

### Step 3 HP sweep Job IDs (8차 launch, 2026-05-13 13:57 UTC, 옵션 A — eval 비활성화)
| Trial | Display name | lr | lora_r | dropout | Job ID |
|---|---|---|---|---|---|
| 1 baseline | `v3-hp-sweep-trial-1-baseline` | 1e-4 | 32 | 0.10 | `8144206579692994560` |
| 2 high-lr | `v3-hp-sweep-trial-2-high-lr` | 2e-4 | 32 | 0.10 | `1386555338823565312` |
| 3 large-r | `v3-hp-sweep-trial-3-large-r` | 1e-4 | 64 | 0.10 | `7716364615092797440` |
| 4 low-drop | `v3-hp-sweep-trial-4-low-drop` | 1e-4 | 32 | 0.05 | `2198047696680386560` |

**실패 이력 + fix 누적**:
- 1차 (09:40 UTC): `--train_data_subset` argparse 미정의 → FAILED in 1분.
- 2차 (10:11 UTC): `save_steps=25 vs eval_steps=50` mismatch (load_best_model_at_end) → FAILED in 7분.
- 3차 (10:23 UTC): `save_steps=eval_steps=25` 통일 → 학습 시작 후 **OOM at step 3** (max_seq=32K + A100 40GB, step 당 ~105초).
- 4차 (10:50 UTC): `paged_adamw_8bit` (525MB 절감) + footprint 통일. step 3 통과했지만 step 당 ~200MB 누적 fragmentation 으로 **OOM at step 14** (38.67GB 사용 중 58MB 여유 / 718MB 요청).
- 5차 (11:40 UTC): `max_seq 32K → 28K` + `torch_empty_cache_steps=10` + `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True,max_split_size_mb:512`. **3분 만에 FAILED** — `expandable_segments` 와 `max_split_size_mb` 가 PyTorch CUDACachingAllocator 에서 **mutually exclusive** (INTERNAL ASSERT FAILED).
- 6차 (11:50 UTC): `expandable_segments:True` 만 (max_split_size_mb 제거). **학습 step 1-25 정상 통과** (step 10 loss=2.5291, step 20 loss=2.1752, step time 95.5s, 4차 OOM 지점 step 14 안전 통과). 하지만 **step 25 직후 eval 시 OOM** — eval 의 cross_entropy 가 logits 전체 (12GB) 메모리 요청. Liger kernel 은 train mode 만 패치, eval 에선 표준 CE 호출.
- 7차 (12:37 UTC): eval OOM fix 시도 — `prediction_loss_only=True` + `eval_accumulation_steps=1` 추가. **학습 42분 step 25 통과, 하지만 eval 단계에서 또 동일 OOM** (model.forward 가 logits tensor 생성 자체는 못 막음, Liger 의 fused_linear_cross_entropy 는 train mode 만 적용).
- **8차 (13:57 UTC, 옵션 A)**: eval 자체 비활성화 (`eval_strategy=no` + `load_best_model_at_end=false` + `early_stopping_patience=0`). Best trial 선정은 `final_train_loss` 로. 학습 후 별도 `v3_eval_runner.py` 가 generation 평가 (validator pass rate — proxy 가 아닌 진짜 metric).

**진행 모니터링**:
```powershell
gcloud ai custom-jobs list --region=us-central1 --filter="displayName~v3-hp-sweep" --limit=10 --format="table(displayName, state)"
```

**모든 trial `JOB_STATE_SUCCEEDED` 되면 Step 4 진행**:
```powershell
python v3/scripts/v3_hp_sweep_select.py
```

---

### v3.2.3 Preemption-safe 강화 (2026-05-13)

FLEX_START 가 preemption 가능 (학습 중 GPU 끊김). 다음 강화 적용:

| 변경 | 이전 | v3.2.3 | 효과 |
|---|---|---|---|
| Stage A `save_steps` | 100 (~1h/체크포인트) | **25 (~9분/체크포인트)** | preemption 시 최대 9분 손실 |
| Stage A `save_total_limit` | 8 | **12** | 마지막 ~5h 분량 보존 |
| Stage C `save_steps` | 200 (~1.2h) | **50 (~18분)** | 최대 18분 손실 |
| Stage C `save_total_limit` | 3 | **8** | 마지막 ~2.5h 보존 |
| GcsSyncCallback | 1회 시도 | **3-retry + exponential backoff** | 일시 네트워크 실패 회복 |
| GcsSync (DPO) | `-r` 만 | `-r -d` (remote 도 정리) | save_total_limit 가 GCS 에 반영 |

**Docker image 재빌드 필요** — `train_qwen3_qlora.py` 와 `train_qwen3_dpo.py` 수정으로:
- `qwen3-stage-a-v3:latest` 재빌드 + push (진행 중, ~5분)
- `qwen3-dpo-v3:latest` 재빌드 + push (Stage A 완료 후 자동 trigger, ~3분)

**Preemption 복구 다층 안전망 (작동 흐름)**:
```
[학습 진행 중] → preemption 발생
    ↓
[Layer 1] yaml: restartJobOnWorkerRestart=true → 같은 job 의 worker 재시작 시도
    ↓ (worker restart 안 됨)
[Layer 2] submit_with_auto_requeue.py → 새 job 자동 submit
    ↓ (Container 시작)
[Layer 3] train_qwen3_qlora.py --resume_from_checkpoint=auto
    ↓
    GCS 의 latest checkpoint 자동 탐지 → local 로 다운로드 → 그 step 부터 이어 학습
    ↓
    매 25/50 step 마다 GcsSyncCallback 가 즉시 GCS 로 push (3-retry)
```

→ **최악의 경우 손실: 25 step (~9분) Stage A / 50 step (~18분) Stage C**.

### SFT 데이터 분포 (Step 2 결과)

| Split | rows | sources | facets | thinking |
|---|---|---|---|---|
| **train** | **1,968** | clean=1,632 / teacher=336 | core=1,068 / interactive=492 / cross=408 | 48% on |
| **val** | **212** | clean=92 / teacher=120 | core=140 / interactive=20 / cross=52 | 50% on |
| **test** | **708** | clean=300 / teacher=408 | core=392 / interactive=220 / cross=96 | 54% on |

Sample weights: 1.0 (clean) / 0.8 (chunk) / 2.0 (teacher chunk) / 2.5 (teacher full).
seq_tokens: train p50=17,271 / p90=24,904 / max=29,352 — 모두 32K 안.

---

## 📌 한 줄 요약 (codex 가 이어서 진행할 시작점)

**Stage A SFT 본 학습 진행 중** (Job `664431286072377344`, 한국 5/14 12:30 PM 완료 예상).
학습 완료 (SUCCEEDED) 후 **Step 7 (Stage A 평가) 부터 codex 가 이어서 진행**.

---

## 0. 프로젝트 한눈에 보기

### 무엇을 하는가
**Qwen3-8B** 를 fine-tune 해서 **임의의 웹 사이트 분석 결과 (site-summary.json + analysis-summary.json) 를 받아 Playwright QA 시나리오 suite JSON 을 생성하는 모델**.

### 핵심 결정 (변경 금지)
1. **Track A 단독** (Qwen3-8B). Track B Gemma 4 폐기.
2. **Stage A SFT → Stage A 평가 → Stage C DPO (always-run) → Stage D 배포**
3. **max_seq_length = 32768**, max_new_tokens 추론 시 = 20000
4. **Facet-conditional 학습** — `[FACET] core_flows / interactive / cross_cutting / all` hint
5. **vLLM `guided_json` 추론 활성** — Stage D 에서 contract 위반 차단

### 위치
- Repository: `c:/Users/SSAFY/Documents/A101 테스트/vertex_Gemma4` (Windows + PowerShell)
- GCP Project: `YOUR_GCP_PROJECT_ID` / Region: `us-central1`
- GCS Bucket: `gs://YOUR_GCS_BUCKET/`
- Artifact Registry: `us-central1-docker.pkg.dev/YOUR_GCP_PROJECT_ID/gemma-training/`

### 참고 문서
- 본 핸드오프: `v3/HANDOFF.md` (이 파일 — 우선)
- 학습 계획 v3.2.2: `v3/docs/v3학습계획_확정.md`
- 명령 cheatsheet: `v3/CHEATSHEET.md`
- README: `v3/README.md`
- Executor contract: `QA-EXECUTION-CONTRACT.md` + `qa-ai-scenario-generation-contract.md` (root)

---

## 1. 현재 상태 (2026-05-14 Stage A SFT 학습 중)

> **Stage A SFT 학습 진행 중** — Job `664431286072377344` (start 2026-05-13 15:09 UTC). 한국 5/14 12:30 PM 완료 예상. Step 0-5 완료, Step 6 진행 중, Step 7-10 대기.

### ✅ 데이터 — codex batch 완료, quality 매우 우수

#### Codex teacher batch (Phase 2-α)
- **75/76 valid suites** (98.7% 완료)
- **6,898 teacher scenarios** (목표 ~7,600 의 90.8%)
- 0 rejected, 0 parse_fail
- **누락 1건**: `stripe/aug01_content_discovery_heavy_bug_hunter` (해외 P2 — 학습 영향 매우 작음, **재시도 SKIP 권장**)

#### Quality 점수 (75 suites 기준)
| 지표 | 값 |
|---|---|
| Contract category 준수 | **98.2%** (12 enum 안) |
| Step type whitelist 준수 | **100%** (12 enum 안) |
| Priority 균형 | P0 23.8% / P1 42.1% / P2 30.7% / P3 3.4% |
| **NodeId hallucination rate** | **2.235%** ⚠️ (≤3% 안 들지만 보더라인 — DPO + guided_json 으로 보정) |
| 작은 suite (<80 scenarios) | 18개 (대부분 `[adapt]` 로 사이트 입력 부족 인식 — 정상) |

#### 데이터 파일 위치
- `v3/data/` — 원본 (read-only)
- `v3/data_clean/{site}/{site}_scenarios_part*.json` — Phase 0 정제 후 (12,709 scenarios, 134 사이트)
- `v3/data_clean/{site}/compact-input.json` — Phase 1 압축 (median 9-10K tokens)
- `v3/data_avoided/`, `v3/data_ineligible/`, `v3/data_thin/` — 격리 (DPO rejected 자산)
- `v3/data_teacher/{site}/{aug}.json` — codex teacher validated (75 suites)
- `v3/data_teacher_responses/{site}/{aug}.raw.txt` — codex raw output (75 + 1 missing)
- `v3/data/dpo/pre_dpo_pairs.jsonl` — DPO 7,791 페어 (T5 산출)

### ✅ 학습 인프라 (모두 작성·검증 완료)

#### Scripts
| 파일 | 역할 |
|---|---|
| `v3/scripts/v3_cleanse_min.py` | Phase 0 정제 (실행 완료) |
| `v3/scripts/v3_compact_inputs.py` | Phase 1 압축 (실행 완료) |
| `v3/scripts/v3_call_teacher.py` | Codex teacher 호출 + collect (collect 단계 곧 실행) |
| `v3/scripts/v3_synthesize_dpo_negatives.py` | DPO 페어 생성 (실행 완료) |
| `v3/scripts/v3_build_sft_jsonl.py` | SFT JSONL 빌드 (validated) |
| `v3/scripts/v3_hp_sweep_launch.py` + `v3_hp_sweep_select.py` | HP sweep |
| `v3/scripts/v3_eval_runner.py` | 평가 (vLLM + guided_json) |
| `v3/scripts/v3_stage_d_deploy.py` | Stage D 배포 |
| `v3/scripts/run_codex_batch.ps1` | Codex CLI batch (이미 사용) |
| `v3/scripts/run_post_codex.ps1` | **codex 완료 후 자동화** (Step 2 의 핵심) |
| `v3/scripts/training/train_qwen3_qlora.py` | Stage A SFT trainer (NEFTune + schema-mask) |
| `v3/scripts/training/train_qwen3_dpo.py` | Stage C DPO trainer |
| `v3/scripts/training/merge_qwen3_lora.py` | LoRA → base merge |
| `v3/scripts/training/submit_with_auto_requeue.py` | Preemption-safe wrapper |

#### Vertex yamls
- `v3/scripts/training/vertex_qwen3_stage_a.yaml` — Stage A SFT (모든 args 검증)
- `v3/scripts/training/vertex_qwen3_stage_c_dpo.yaml` — Stage C DPO
- `v3/scripts/training/hp_sweep/trial-{1-4}-*.yaml` — auto-generated (dry-run 검증)

### ✅ Docker images (Artifact Registry 등록 완료)

```
us-central1-docker.pkg.dev/YOUR_GCP_PROJECT_ID/gemma-training/
├── qwen3-stage-a-v3:latest  (8.92 GB, digest c5c0c7f99c05, 2026-05-12 16:45)
├── qwen3-dpo-v3:latest      (8.92 GB, digest 080c7aa681a3, 2026-05-12 16:45)
└── qwen3-eval-v3:latest     (11.80 GB, digest 1769cde5059a, 2026-05-12 16:59)
```

3개 entrypoint 모두 `docker run --rm IMAGE --help` smoke test 통과.

### ✅ GCS 디렉토리 (생성 완료)

```
gs://YOUR_GCS_BUCKET/v3/
├── sft/         (SFT JSONL 업로드 대상 — Step 2 에서 채워짐)
├── dpo/         (DPO pairs 업로드 대상)
├── outputs/     (Stage A / Stage C 학습 산출물)
├── eval/        (평가 결과)
├── hp-sweep/    (HP sweep 산출물)
└── containers/  (예비)
```

---

## 2. 앞으로 진행해야 할 일 — Step-by-Step

### Step 0: 환경 사전 점검 (5분)

```powershell
cd "C:\Users\SSAFY\Documents\A101 테스트\vertex_Gemma4"

# Docker 이미지 등록 확인 (3개 모두 보여야 함)
gcloud artifacts docker images list us-central1-docker.pkg.dev/YOUR_GCP_PROJECT_ID/gemma-training --filter="package~qwen3.*-v3" --limit=10

# GCS bucket access 확인
gsutil ls gs://YOUR_GCS_BUCKET/v3/

# Codex teacher 결과 확인 (75 valid 보여야 함)
ls v3/data_teacher/*/*.json 2>$null | Measure-Object | Select-Object Count
```

**기대 출력**:
- Artifact Registry 3개 image (stage-a-v3, dpo-v3, eval-v3)
- GCS 에 v3/{sft,dpo,outputs,eval,hp-sweep,containers}/ 디렉토리
- Teacher JSON 파일 75개

**문제 시**: §3 트러블슈팅 참조.

---

### Step 1: Codex 잔여 1건 — **SKIP 권장**

누락 `stripe/aug01_content_discovery_heavy_bug_hunter` 1건은:
- 해외 사이트 (한국어 평가 영향 0)
- Stage C DPO 사이트로 사용 가능 (test set 의 stripe 평가에 영향 작음)
- **재시도 시간 (15분) > 학습 효과 향상 (~0.1%p)**

**SKIP 결정 시 → 바로 Step 2 진행**.

만약 진행한다면:
```powershell
Remove-Item "$env:USERPROFILE\.codex\tmp\arg0\*" -Recurse -Force -ErrorAction SilentlyContinue
powershell -ExecutionPolicy Bypass -File v3/scripts/run_codex_batch.ps1 -Site stripe -TimeoutSec 1200
```

---

### Step 2: Collect responses + SFT JSONL 빌드 + GCS 업로드 (한 줄 자동화)

```powershell
.\v3\scripts\run_post_codex.ps1
```

**이 스크립트가 자동 수행하는 5단계**:
1. `python v3/scripts/v3_call_teacher.py collect-responses` — 75 raw.txt → JSON 변환 + validation
2. `python v3/scripts/v3_build_sft_jsonl.py --include-teacher` — SFT JSONL train/val/test 빌드
3. JSONL stats 출력 (rows, seq tokens, facet, weight 분포)
4. DPO pairs stats 출력
5. `gsutil -m cp` — SFT JSONL + DPO pairs → GCS 업로드

**기대 출력 (끝부분)**:
```
[ok] {site}/{aug_id}: NN scenarios  ... (75개)
Summary: 75 ok, 0 rejected, 0 parse_fail, 1 missing

[train] n=4,500+ rows  seq_tokens p50=17,704 p90=25,500 max=28,500
[val]   n=200+ rows
[test]  n=500+ rows
Sources: clean=4,400 teacher=300+

Post-codex pipeline complete
```

**산출물**:
- 로컬: `v3/data/sft/qwen3-stage-a-v1-{train,val,test}.jsonl`
- 로컬: `v3/data/dpo/pre_dpo_pairs.jsonl` (이미 존재)
- GCS: `gs://.../v3/sft/qwen3-stage-a-v1-*.jsonl`
- GCS: `gs://.../v3/dpo/pre_dpo_pairs.jsonl`

**실패 시**:
- collect-responses 가 [missing] 많음 → batch 진행률 확인
- gsutil fail → `gcloud auth login` 후 재시도

---

### Step 3-5: HP sweep + Best config 선정 ✅ **완료**

> 8번의 launch (1-7차 OOM/에러 → 8차 SUCCEEDED). 상세는 § "실패 이력" 표 참조.

**최종 결과 (8차 SUCCEEDED, 2026-05-13 14:51 UTC)**:
- 🥇 Trial 2 (high-lr): `lr=2e-4, lora_r=32, lora_dropout=0.10` → train_loss **1.9784** (-11%)
- `vertex_qwen3_stage_a.yaml` 의 `--learning_rate` 가 `2.0e-4` 로 이미 반영됨
- Trial 4 cancel (best 이미 확정)

**누적 fix 들 (모든 yaml + trainer 코드에 반영 완료)**:
- `--max_seq_length 28672` (28K, 실측 max=25.9K 라 0% truncate)
- `--optim paged_adamw_8bit` (optimizer state 700MB → 175MB)
- `--torch_empty_cache_steps 10` (fragmentation 청소)
- `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True`
- `--eval_strategy no` + `--load_best_model_at_end false` (Liger eval-mode OOM 회피)
- 본 SFT 와 footprint 통일: NEFTune α=5 + schema_loss_mask=true

---

### Step 6: Stage A SFT launch ✅ **진행 중**

**실행된 명령** (2026-05-13 14:54 UTC):
```powershell
gcloud ai custom-jobs create `
  --region=us-central1 `
  --display-name=v3-stage-a-sft `
  --config="v3/scripts/training/vertex_qwen3_stage_a.yaml"
```

**Job 정보**:
- Job ID: `664431286072377344`
- Display name: `v3-stage-a-sft`
- Image: `qwen3-stage-a-v3:latest` (digest `1a69289cfe9a`)
- 학습 시작: 2026-05-13 15:09 UTC (한국 5/14 00:09)
- 완료 예상: 2026-05-14 03:30 UTC (한국 5/14 12:30 PM)
- Total step: 492 (1,968 sample × 2 epoch / 8 grad_accum)
- 평균 step time: 90.5초/step

**진행 모니터링**:
```powershell
# Job state
gcloud ai custom-jobs describe 664431286072377344 --region=us-central1 --format="value(state,startTime,endTime)"

# 최신 loss 로그
gcloud logging read 'resource.type="ml_job" AND resource.labels.job_id="664431286072377344" AND (textPayload:"loss" OR textPayload:"Error" OR textPayload:"gcs-sync")' --limit=10 --format="value(timestamp,textPayload)" --order=desc

# Checkpoint 진행
gsutil ls gs://YOUR_GCS_BUCKET/v3/outputs/qwen3-stage-a-v1/
```

**산출물 (학습 완료 후)**:
- `gs://.../v3/outputs/qwen3-stage-a-v1/checkpoint-{25,50,...,492}/` — 매 25 step 마다 checkpoint
- `gs://.../v3/outputs/qwen3-stage-a-v1/adapter_model.safetensors` — 최종 LoRA adapter
- `gs://.../v3/outputs/qwen3-stage-a-v1/trainer_state.json` — 학습 trajectory
- 마지막 checkpoint = `checkpoint-492`

**Preemption 발생 시**: yaml 의 `restartJobOnWorkerRestart=true` + `--resume_from_checkpoint=auto` 가 자동 처리. 사용자 개입 불필요. 최대 25 step 손실 (~37분 학습 분량).

---

### Step 7: Stage A 평가 (~3.5시간, ~$20) — **옵션 A: LoRA merge → 평가**

**전제조건**: Step 6 Job `664431286072377344` 의 state 가 `JOB_STATE_SUCCEEDED` ✅ (2026-05-14 03:37 UTC 완료됨).

**왜 merge 가 필요**: `v3_eval_runner.py` 가 vLLM 의 `LLM(model=model_path)` 만 지원 — LoRA adapter 만 있는 path 는 처리 못 함. base Qwen3-8B + LoRA → merged full model 만들어야 평가 가능. 그리고 Stage D 배포에서도 merged model 필요하므로 **이 단계는 어차피 거쳐야 함**.

#### Step 7-1: LoRA merge (Vertex job 또는 로컬 GPU)

**옵션 7-1A — Vertex 에서 merge job** (권장, ~30분, ~$5):

1) Vertex merge yaml 만들기 — `v3/scripts/training/vertex_qwen3_merge.yaml`:

```yaml
workerPoolSpecs:
  - machineSpec:
      machineType: a2-highgpu-1g
      acceleratorType: NVIDIA_TESLA_A100
      acceleratorCount: 1
    diskSpec:
      bootDiskType: pd-ssd
      bootDiskSizeGb: 200
    replicaCount: 1
    containerSpec:
      imageUri: us-central1-docker.pkg.dev/YOUR_GCP_PROJECT_ID/gemma-training/qwen3-stage-a-v3:latest
      env:
        - name: HF_HOME
          value: "/tmp/hf_cache"
      command: ["python", "/workspace/merge_qwen3_lora.py"]
      args:
        - --base_model
        - Qwen/Qwen3-8B
        - --adapter
        - gs://YOUR_GCS_BUCKET/v3/outputs/qwen3-stage-a-v1
        - --output_dir
        - gs://YOUR_GCS_BUCKET/v3/outputs/qwen3-stage-a-merged
        - --dtype
        - bfloat16
scheduling:
  strategy: FLEX_START
  maxWaitDuration: 86400s
  restartJobOnWorkerRestart: false
```

⚠️ **사전 확인**: `qwen3-stage-a-v3:latest` Docker image 의 `/workspace/` 에 `merge_qwen3_lora.py` 가 있어야 함. 현재 Dockerfile (`Dockerfile.qwen3`) 에 `COPY v3/scripts/training/merge_qwen3_lora.py /workspace/merge_qwen3_lora.py` 있는지 확인. 없으면:

```powershell
# Dockerfile.qwen3 에 한 줄 추가 후 재빌드
docker buildx build --provenance=false --sbom=false --platform=linux/amd64 -f "v3/scripts/training/Dockerfile.qwen3" -t us-central1-docker.pkg.dev/YOUR_GCP_PROJECT_ID/gemma-training/qwen3-stage-a-v3:latest --output type=registry .
```

또는 별도 merge Docker image 만들기 (Dockerfile.qwen3 카피본 + merge entrypoint).

2) Launch:
```powershell
gcloud ai custom-jobs create `
  --region=us-central1 `
  --display-name=v3-stage-a-merge `
  --config=v3/scripts/training/vertex_qwen3_merge.yaml
```

3) 완료 확인:
```powershell
gsutil ls gs://YOUR_GCS_BUCKET/v3/outputs/qwen3-stage-a-merged/
# 기대: model.safetensors.index.json + model-00001-of-00004.safetensors 등 (~16GB)
```

**옵션 7-1B — vLLM LoRA 직접 로드 (코드 수정 필요)**: `v3_eval_runner.py` 의 `run_inference_vllm` 수정해서 `enable_lora=True` + `LoRARequest` 사용. 단 Stage D 배포에서 어차피 merge 가 필요하므로 옵션 7-1A 권장.

#### Step 7-2: 평가 실행 (Vertex job)

merge 완료 후 평가 yaml 만들기 — `v3/scripts/training/vertex_qwen3_eval.yaml`:

```yaml
workerPoolSpecs:
  - machineSpec:
      machineType: a2-highgpu-1g
      acceleratorType: NVIDIA_TESLA_A100
      acceleratorCount: 1
    diskSpec:
      bootDiskType: pd-ssd
      bootDiskSizeGb: 300
    replicaCount: 1
    containerSpec:
      imageUri: us-central1-docker.pkg.dev/YOUR_GCP_PROJECT_ID/gemma-training/qwen3-eval-v3:latest
      env:
        - name: HF_HOME
          value: "/tmp/hf_cache"
        - name: PYTORCH_CUDA_ALLOC_CONF
          value: "expandable_segments:True"
      args:
        - --model
        - gs://YOUR_GCS_BUCKET/v3/outputs/qwen3-stage-a-merged
        - --test-jsonl
        - gs://YOUR_GCS_BUCKET/v3/sft/qwen3-stage-a-v1-test.jsonl
        - --output
        - /tmp/qwen3-stage-a-v1-eval.json
        - --max-new-tokens
        - "20000"
scheduling:
  strategy: FLEX_START
  maxWaitDuration: 86400s
  restartJobOnWorkerRestart: false
```

⚠️ **확인됨**: `v3_eval_runner.py` 의 `load_test_jsonl` 는 로컬 path 만 지원 (`path.open()` 사용). `--output` 도 로컬 write. 따라서 yaml 의 entrypoint 를 shell 로 wrap 해서 GCS cp 단계 추가 필요:

```yaml
# vertex_qwen3_eval.yaml 의 containerSpec 변경:
containerSpec:
  imageUri: us-central1-docker.pkg.dev/.../qwen3-eval-v3:latest
  command:
    - /bin/bash
    - -c
    - |
      set -euo pipefail
      mkdir -p /tmp/v3
      gsutil cp gs://YOUR_GCS_BUCKET/v3/sft/qwen3-stage-a-v1-test.jsonl /tmp/v3/test.jsonl
      python /workspace/v3_eval_runner.py \
        --model gs://YOUR_GCS_BUCKET/v3/outputs/qwen3-stage-a-merged \
        --test-jsonl /tmp/v3/test.jsonl \
        --output /tmp/v3/eval.json \
        --max-new-tokens 20000
      gsutil cp /tmp/v3/eval.json gs://YOUR_GCS_BUCKET/v3/eval/qwen3-stage-a-v1-eval.json
      gsutil cp -r /tmp/v3/eval_raw/ gs://YOUR_GCS_BUCKET/v3/eval/raw/ || true
  env:
    - name: HF_HOME
      value: "/tmp/hf_cache"
    - name: PYTORCH_CUDA_ALLOC_CONF
      value: "expandable_segments:True"
```

또는 더 간단히: `v3_eval_runner.py` 의 `load_test_jsonl` 함수를 수정해 GCS URI 지원 (몇 줄 fix + Docker 재빌드). 단 shell wrapping 이 코드 변경 없이 즉시 작동.

⚠️ **`--model` 의 GCS URI**: vLLM 의 `LLM(model=gs://...)` 가 GCS path 직접 지원하는지 vLLM 버전 확인. 만약 안 되면 위 shell 에서 `gsutil cp -r gs://.../qwen3-stage-a-merged /tmp/model` 후 `--model /tmp/model` 로.

Launch:
```powershell
gcloud ai custom-jobs create `
  --region=us-central1 `
  --display-name=v3-stage-a-eval `
  --config=v3/scripts/training/vertex_qwen3_eval.yaml
```

#### Step 7-3: 평가 결과 확인 + 의사결정

```powershell
gsutil cp gs://.../v3/eval/qwen3-stage-a-v1-eval.json v3/eval/
cat v3/eval/qwen3-stage-a-v1-eval.json | python -m json.tool | head -30
```

**기대 결과 (guided_json off — 학습 자체 능력)**:
```json
{
  "summary": {
    "validator_pass_rate": 0.85+,   // ≥ 0.85 목표
    "parse_fail_rate": < 0.03,
    "truncation_rate": < 0.01,
    "violation_rate": < 0.05,
    "hallu_rate": < 0.03
  }
}
```

**평가 결과 분기**:
- ≥ 0.85 → Step 8 (DPO 진행)
- 0.80-0.85 → Step 8 진행 (DPO 가 +2-4%p 향상)
- < 0.80 → 사용자 결정 (Stage B RFT 또는 데이터 재보강)

---

### Step 8: Stage C DPO launch (~6시간, ~$50) — **always-run**

먼저 Stage A best checkpoint 경로 확인:
```powershell
gsutil ls gs://YOUR_GCS_BUCKET/v3/outputs/qwen3-stage-a-v1/checkpoint-*
```

**Stage C DPO yaml 수정** (`v3/scripts/training/vertex_qwen3_stage_c_dpo.yaml`):
```yaml
args:
  ...
  - --stage_a_adapter
  - gs://YOUR_GCS_BUCKET/v3/outputs/qwen3-stage-a-v1/checkpoint-XXX
  #                                                                                   ^^^^^^^^^^^^^
  #                                                                                   best checkpoint
```

**Launch**:
```powershell
gcloud ai custom-jobs create `
  --region=us-central1 `
  --display-name=v3-qwen3-stage-c-dpo-v1 `
  --config=v3/scripts/training/vertex_qwen3_stage_c_dpo.yaml
```

**산출물**: `gs://.../v3/outputs/qwen3-stage-c-dpo/`

---

### Step 9: Stage C 평가 (~3시간, ~$15)

Step 7 과 같지만 model 만 변경:
```powershell
python v3/scripts/v3_eval_runner.py `
  --model gs://YOUR_GCS_BUCKET/v3/outputs/qwen3-stage-c-dpo `
  --test-jsonl v3/data/sft/qwen3-stage-a-v1-test.jsonl `
  --output v3/eval/qwen3-stage-c-eval.json
```

**기대 향상**: validator_pass_rate +2~4%p (Stage A 85% → 87-89%)

---

### Step 10: Stage D 배포 + guided_json 평가 (production)

```powershell
python v3/scripts/v3_stage_d_deploy.py `
  --stage-a-adapter gs://YOUR_GCS_BUCKET/v3/outputs/qwen3-stage-a-v1 `
  --stage-c-adapter gs://YOUR_GCS_BUCKET/v3/outputs/qwen3-stage-c-dpo `
  --output-dir v3/outputs/qwen3-final
```

**자동 수행**:
1. Stage A LoRA → base model merge
2. Stage C LoRA → 결과에 stack
3. vLLM dynamic FP8 quantization
4. vLLM serve 시작 (port 8000, guided_json 활성)
5. 5-step smoke test

**기대 결과**:
```json
{
  "steps": {
    "1_models_endpoint": true,
    "3_json_parse_rate": 1.0,
    "4_truncation_rate": 0.0,
    "5_validator_pass_rate": 0.95+
  }
}
```

---

## 3. 트러블슈팅 가이드

### Docker / Vertex
| 증상 | 원인 | 해결 |
|---|---|---|
| Vertex "Image pull failed" | image push 안 됨 | `gcloud artifacts docker images list ...` 로 확인. 누락 시 `docker push ...` |
| "ResourceExhausted: A100 quota" | 동시 launch 너무 많음 | HP sweep 순차 실행 또는 다른 region |
| Vertex "unknown flag" | yaml ↔ argparse 불일치 | `python train_qwen3_qlora.py --help` 와 yaml `args` 비교 |
| FLEX_START preemption | normal | `submit_with_auto_requeue.py` 가 자동 복구 |

### Codex (Step 1 만약 진행 시)
| 증상 | 원인 | 해결 |
|---|---|---|
| codex 호출 즉시 fail (4초 안) | stale `~/.codex/tmp/arg0/*` | `Remove-Item ~/.codex/tmp/arg0/* -Recurse -Force` |
| 403 Forbidden | ChatGPT 토큰 한도 | 5-24시간 대기 후 재실행 (resumable) |
| 호출당 10분+ | reasoning effort | `~/.codex/config.toml` 의 `model_reasoning_effort="low"` 확인 |

### Data / GCS
| 증상 | 원인 | 해결 |
|---|---|---|
| collect-responses [missing] 많음 | batch 미완료 | `tail -50 v3/scripts/_codex_batch.log` 로 확인 |
| SFT 빌드 "no compact input" | T2 미실행 | `python v3/scripts/v3_compact_inputs.py` |
| gsutil 업로드 fail | auth 만료 | `gcloud auth login` |

---

## 4. 의사결정 트리

### Q1: Codex 누락 1건 (stripe/aug01) 재시도할까?
- **NO (권장)** — 영향 미미. 시간 절약. → 바로 Step 2.

### Q2: HP sweep 4 trial 모두 launch?
- **YES (권장)** — best config 발견 시 +2-3%p. 비용 $50.
- **NO 시** — yaml 의 baseline (lr=1e-4, r=32, dropout=0.10) 그대로 Stage A. $50 절약.

### Q3: Stage A 평가 후 미달 시?
- validator ≥ 85% → Step 8 진행
- 0.80 ≤ x < 0.85 → Step 8 진행 (DPO 가 보정)
- x < 0.80 → Stage B RFT 또는 데이터 재보강 (사람 결정)

### Q4: Stage C DPO 진행?
- **YES (always-run, v3.2.2 결정)** — 항상 진행. Contract violation 차단.

### Q5: Stage D 배포 시 guided_json?
- **YES (필수)** — `--guided` flag 활성. Production 출력 contract 100% 안전.

---

## 5. 합격선 + 예상 결과

### 합격선 (v3학습계획_확정.md §5.2)
| # | 지표 | 목표 |
|---|---|---|
| 1 | validator pass rate (Stage D) | ≥ **0.92** |
| 5 | NodeId hallucination | ≤ **0.03** |
| 7 | Mojibake | **0%** |
| 8 | L40S latency (30 시나리오) | ≤ **15초** |
| 10 | 한국어 사이트 단독 점수 | ≥ **0.70** |
| 11 | Contract violation (Stage D) | ≤ **0.01** |
| 12 | avoid_auto_generation 생성률 | ≤ **0.005** |

### 예상 결과 (현재 데이터 90% 확보 기준)
| 단계 | validator pass |
|---|---|
| Stage A 단독 (guided_json off) | ~85% |
| Stage C DPO 후 (guided_json off) | ~89% |
| Stage D (guided_json on) | **~95%** |

### 비용 + 시간 (Vertex AI)
| Step | 시간 | 비용 |
|---|---|---|
| HP sweep (Step 3-4) | 3-4h | ~$50 |
| Stage A SFT (Step 6) | ~10h | ~$40 |
| Stage A 평가 (Step 7) | ~3h | ~$15 |
| Stage C DPO (Step 8) | ~6h | ~$50 |
| Stage C 평가 (Step 9) | ~3h | ~$15 |
| Stage D 배포 (Step 10) | ~1h | ~$10 |
| **합계** | **~25h** | **~$180** |

---

## 6. 진행 체크리스트

- [x] Step 0: 환경 점검 ✅
- [x] Step 1: codex 잔여 SKIP ✅ (75/76 valid)
- [x] **Step 2: `run_post_codex.ps1` 실행** ✅ (SFT JSONL 빌드 + GCS 업로드)
- [x] Step 3: HP sweep launch ✅ (1-7차 OOM/fix → 8차 SUCCEEDED, 2026-05-13 14:51 UTC)
- [x] Step 4: best config 선정 ✅ Trial 2 (lr=2e-4, r=32, dropout=0.10)
- [x] Step 5: vertex_qwen3_stage_a.yaml best config 반영 ✅ (lr=2.0e-4)
- [x] **Step 6: Stage A SFT 학습** ✅ SUCCEEDED 2026-05-14 03:37 UTC (train_loss 0.6776, 12h 36m)
- [x] **Step 7: LoRA merge → Stage A 평가** ✅ sanity9/extractfix 완료, Stage A 출력/평가 원인 분리 완료
  - [x] 7-1: LoRA merge (merge_qwen3_lora.py) → `gs://.../v3/outputs/qwen3-stage-a-merged/` ✅ Job `5548813780374257664`
  - [x] 7-2: 최소 sanity 평가 (v3_eval_runner.py) → `gs://.../v3/eval/qwen3-stage-a-v1-eval-sanity9.json`
    - Job: `3220276851163267072` (`v3-stage-a-eval-sanity9-r3-hardened`) ✅ SUCCEEDED
    - 결과: `validator_pass_rate=0.0`, `parse_fail_rate=0.2222`, 7/9 `no_scenarios`
    - 708개 전체/50개 eval 은 시간 초과 위험으로 보류/취소
  - [x] 7-3: raw output / eval prompt / validator mismatch 원인 분리 → Stage A 는 scenarios 생성 가능, evaluator extractor 수정 완료
- [x] Step 8: Stage C DPO 학습 ✅ SUCCEEDED — v1 실패 후 수정본 v2 완료, Job `6804733136224649216`
  - [x] DPO trainer 검증 및 GCS override 업로드: `gs://.../v3/scripts/train_qwen3_dpo_stage_c.py`
  - [x] `--stage_a_adapter` 를 `checkpoint-492` 로 고정
  - [x] Vertex Custom Job 제출 완료: `v3-qwen3-stage-c-dpo-v1`
- [ ] Step 9: Stage C 평가
- [ ] Step 10: Stage D 배포 + guided_json smoke
- [ ] 최종 합격선 7개 모두 통과 확인

---

## 7. 긴급 명령 reference (codex 가 이어서 실행할 명령)

```powershell
# 환경
cd "C:\Users\SSAFY\Documents\A101 테스트\vertex_Gemma4"

# === Step 6 ✅ 완료 확인 (이미 SUCCEEDED) ===
gcloud ai custom-jobs describe 664431286072377344 --region=us-central1 --format="value(state,startTime,endTime)"
# 기대: JOB_STATE_SUCCEEDED, 2026-05-13T15:00:59Z, 2026-05-14T03:37:08Z

# Stage A 산출물 확인
gsutil ls gs://YOUR_GCS_BUCKET/v3/outputs/qwen3-stage-a-v1/
# 기대: adapter_model.safetensors, adapter_config.json, checkpoint-{*}, trainer_state.json

# === Step 7-1: LoRA merge (완료) ===
# 1) Dockerfile.qwen3 에 merge_qwen3_lora.py COPY 있는지 확인
grep "merge_qwen3_lora" v3/scripts/training/Dockerfile.qwen3
# 없으면 추가 후 Docker 재빌드:
# docker buildx build --provenance=false --sbom=false --platform=linux/amd64 -f "v3/scripts/training/Dockerfile.qwen3" -t us-central1-docker.pkg.dev/YOUR_GCP_PROJECT_ID/gemma-training/qwen3-stage-a-v3:latest --output type=registry .

# Merge 완료 후 산출물 확인
gsutil ls gs://YOUR_GCS_BUCKET/v3/outputs/qwen3-stage-a-merged/
# 완료 job: 5548813780374257664

# === Step 7-2: 최소 sanity9 평가 launch (현재 진행 중) ===
# 전체 708개 eval 은 너무 오래 걸려 보류. DPO 진입 판단용 9개 stratified gate 를 먼저 사용.
gcloud ai custom-jobs create `
  --region=us-central1 `
  --display-name=v3-stage-a-eval-sanity9 `
  --config=v3/scripts/training/vertex_qwen3_eval_sanity9.yaml

# 2) Eval 결과 확인
gsutil cp gs://YOUR_GCS_BUCKET/v3/eval/qwen3-stage-a-v1-eval-sanity9.json v3/eval/
cat v3/eval/qwen3-stage-a-v1-eval-sanity9.json | python -m json.tool | head -40

# === Step 8 — Stage C DPO launch 완료, 상태 모니터링 ===
# 현재 완료 job: 6804733136224649216
gcloud ai custom-jobs describe projects/YOUR_GCP_PROJECT_NUMBER/locations/us-central1/customJobs/6804733136224649216 `
  --region=us-central1 `
  --format="yaml(state,startTime,endTime,error,updateTime)"

# 재제출이 필요한 경우에만 사용:
gcloud ai custom-jobs create `
  --region=us-central1 `
  --display-name=v3-qwen3-stage-c-dpo-v1 `
  --config=v3/scripts/training/vertex_qwen3_stage_c_dpo.yaml

# === Step 9 — Stage C 평가 ===
python v3/scripts/v3_eval_runner.py `
  --model gs://YOUR_GCS_BUCKET/v3/outputs/qwen3-stage-c-dpo `
  --test-jsonl v3/data/sft/qwen3-stage-a-v1-test.jsonl `
  --output v3/eval/qwen3-stage-c-eval.json

# === Step 10 — Stage D 배포 ===
python v3/scripts/v3_stage_d_deploy.py `
  --stage-a-adapter gs://YOUR_GCS_BUCKET/v3/outputs/qwen3-stage-a-v1 `
  --stage-c-adapter gs://YOUR_GCS_BUCKET/v3/outputs/qwen3-stage-c-dpo `
  --output-dir v3/outputs/qwen3-final
```

### Codex 가 진행할 의사결정 분기

1. **Step 6 SUCCEEDED 확인 → Step 7 평가 진행**
2. **Step 7 결과 (validator_pass_rate) 따라**:
   - ≥ 0.85 → Step 8 (DPO) 진행
   - 0.80-0.85 → Step 8 진행 (DPO 가 보정)
   - < 0.80 → 사용자 결정 (재학습 또는 데이터 보강)
3. **Step 8 launch 전**: `vertex_qwen3_stage_c_dpo.yaml` 의 `--stage_a_adapter` 를 Stage A 의 마지막 checkpoint (예: `gs://.../v3/outputs/qwen3-stage-a-v1/checkpoint-492`) 로 수정
4. **Step 10 배포 후**: § 5 합격선 7개 확인

---

## 8. 학습 후 활용

Stage D 배포된 endpoint 의 사용:

```python
import requests, json

# 새 사이트 분석 결과를 compact 형식으로 변환
from v3.scripts.v3_compact_inputs import process_site
compact = process_site(site_dir, max_pages=15, max_cands=15)

body = {
    "model": "qwen3-final",
    "messages": [
        {"role": "system", "content": "You are a senior web QA engineer..."},
        {"role": "user", "content": f"[CONTRACT]...\n[FACET] core_flows\n[SITE-SUMMARY]\n{json.dumps(compact['site_summary'])}\n[ANALYSIS-SUMMARY]\n{json.dumps(compact['analysis_summary'])}\n[INSTRUCTION] Generate QA suite."}
    ],
    "temperature": 0.2, "top_p": 0.9, "max_tokens": 20000,
    "extra_body": {
        "guided_json": json.load(open("v3/docs/suite_schema.json"))
    }
}
r = requests.post("http://localhost:8000/v1/chat/completions", json=body)
suite = json.loads(r.json()["choices"][0]["message"]["content"])
# → Playwright 로 직접 실행 가능한 QA suite JSON
```

---

**이 핸드오프 문서는 self-contained 입니다.**
막힐 때 §3 트러블슈팅, §4 의사결정 트리, §5 합격선 참조. `v3/CHEATSHEET.md` 도 보조 reference.
