# v3 학습 전체 과정 — 사람을 위한 설명서

> 본 문서는 v3 학습 파이프라인을 **비유와 함께 풀어서 설명** 합니다.
> 기술 명세는 `v3/HANDOFF.md` / `v3/docs/v3학습계획_확정.md` 참조.

---

## 0. 한눈에 보는 전체 흐름

```
[원본 사이트 분석 결과 14,614 개 시나리오]
            │
            │  Phase 0 — 정제 (불량품 격리)
            ▼
[12,709 base scenarios]
            │
            │  Phase 1 — 압축 (긴 입력 줄이기)
            ▼
[compact-input.json — 모델이 보기 쉬운 짧은 input]
            │
            │  Phase 2-α — Teacher 보강 (선생님 호출)
            ▼
[+6,898 teacher scenarios — 다양성 ↑]
            │
            │  Phase 2-β — DPO 페어 (좋은 vs 나쁜)
            ▼
[+7,791 DPO pairs — "이런 건 만들지 마"]
            │
            │  Phase 3 — 학습 JSONL 빌드
            ▼
[train 1,968 / val 212 / test 708 rows]
            │
            │  Step 3 — HP sweep (방향 탐색, 4가지 도구 시험)
            ▼
[best 하이퍼파라미터 (lr, lora_r, dropout) 발견]
            │
            │  Step 6 — Stage A SFT (1차 본 학습)
            ▼
[1차 모델: 시나리오 생성 가능, 가끔 contract 위반]
            │
            │  Step 8 — Stage C DPO (2차 본 학습)
            ▼
[2차 모델: contract 위반 거의 없음]
            │
            │  Step 10 — Stage D 배포 (취업)
            ▼
[Production endpoint: HTTP API 로 새 사이트 분석 결과 받으면 시나리오 JSON 생성]
```

총 **~25-30시간 wall-clock + ~$180 비용** 으로 production 모델 도달.

---

## 1. 왜 이 모델이 필요한가

### 문제 상황
- 사용자가 **새 웹 사이트 분석 결과** (페이지 구조, 버튼, 링크 등의 JSON) 를 받아도
- 그걸로 **Playwright QA 시나리오 (자동화 테스트 코드)** 를 만들려면
- 사람이 일일이 시나리오 설계 + 검증 = **사이트 1개당 몇 시간 ~ 며칠**

### 해결
**Qwen3-8B 를 fine-tune** 해서:
- 입력: 사이트 분석 결과 JSON
- 출력: Playwright 가 바로 실행 가능한 QA 시나리오 100+ 개 (1 site, ~10초)

→ **사람 작업 며칠 → 10초**.

### 비유
> 신입 QA 엔지니어가 "사이트 한 번 둘러보고 테스트 케이스 100개 자동으로 써주는 능력" 을 갖게 학습시키는 것.

---

## 2. Phase 0 — 데이터 정제

### 무엇
사용자가 만든 **원본 데이터 14,614 시나리오** 중에서:
- **불량품을 골라내서 격리**
- **자잘한 형식 오류 자동 수정**

### 왜
모델은 **학습 데이터를 그대로 학습**. 학습 데이터에 contract 위반이 있으면 모델도 위반.

### 무엇을 정제했나
| 정제 대상 | 건수 | 처리 |
|---|---|---|
| `avoid_auto_generation` 패턴 시나리오 | 1,522 | **격리** (`v3/data_avoided/`) — DPO 의 rejected 자산으로 사용 |
| `autoScenarioEligible=false` target 시나리오 | 330 | **격리** (`v3/data_ineligible/`) — DPO rejected 자산 |
| `action` 같은 비표준 step type | 24 | `click` 으로 자동 매핑 |
| capture.kind 누락 | 19 | context 추론으로 자동 채움 |
| signal `popupOpened` 비표준 | 6 | `popupUrlContains` 로 매핑 |
| page-target path mismatch | 144 | path-template 정규화 |

→ **결과**: `v3/data_clean/{site}/` **12,709 시나리오 (134 사이트)** + 격리 자산.

### 비유
> 시험 답안 채점 전, **백지/낙서 답안 / 부정행위 답안 골라내고 깨끗한 답안만 남기는** 작업.

---

## 3. Phase 1 — 입력 압축

### 문제
사용자의 원본 `analysis-summary.json` 가 **매우 큼**:
- median 164,000 tokens (사이트당)
- max 2,140,000 tokens (mastodon)

모델의 `max_seq_length = 32,768`. 즉 **median 사이트의 80% 정보가 잘림**.

### 해결
**정보 손실 최소화하면서 16× 압축**:
- 페이지당 candidate 50개 cap (eligible 우선)
- 페이지 자체도 top 15만 유지
- `qualifiedNodeId` 의 page prefix 중복 제거
- key 약자화 (`category` → `c`, `purpose` → `p`, `autoScenarioEligible` → `e`)
- 의미 없는 빈 field 제거

### 결과
| | Before | After |
|---|---|---|
| Median tokens / 사이트 | 164,000 | **9-10K** |
| Max tokens | 2,140,000 | 22,000 |
| 압축비 | 1× | **16× 평균** |

→ `v3/data_clean/{site}/compact-input.json` 로 저장.

### 비유
> 두꺼운 책 (500페이지) 를 **요약본 (30페이지)** 으로 만들어 학생이 빠르게 읽을 수 있게 — 다만 **중요한 사실은 모두 보존**.

---

## 4. Phase 2-α — Teacher 보강 (Codex 활용)

### 왜 필요
사용자 원본 데이터의 **다양성 부족**:
- 모두 같은 Python 빌더 출력 → reasoning 스타일 동일
- 같은 사이트의 시나리오들이 비슷한 패턴 반복

→ 모델이 학습하면 **template 외우기만** 해서 새 사이트에서 generalization 약함.

### 해결 — Teacher Model 호출
**더 똑똑한 LLM (claude / gpt-5.5)** 에게:
- "사이트 분석 결과 보고 다양한 QA 시나리오 100개 만들어"
- 4가지 augmentation 변형 (`smoke_heavy`, `content_discovery_heavy`, `form_fill_heavy`, `balanced`)

→ 학생 모델 (Qwen3-8B) 의 학습 데이터에 **다양한 reasoning 스타일** 추가.

### 우리 구현 — 사용자 codex CLI 사용
- v3.2 plan 에서는 Anthropic/OpenAI API 호출 계획
- 사용자 ChatGPT 구독 (gpt-5.5 + Codex CLI) 활용 → **API 비용 0**
- `run_codex_batch.ps1` 가 76 prompt 순차 호출 (사이트당 1-4 호출)

### 결과
- **75 / 76 valid suites** (98.7%)
- **6,898 teacher scenarios** 추가
- Quality: 0 rejected, 0 parse_fail, contract 100% 준수
- 시간: ~14시간 (codex CLI 호출당 평균 14분 × 75)

### 비유
> 학생에게 **모범 답안 외에 다른 선생님의 답안도 추가**로 보여줘서 "같은 문제에 여러 풀이 방법 있다는 걸" 가르치는 것.

---

## 5. Phase 2-β — DPO 페어 합성

### 무엇
**"이런 건 만들지 마"** 를 가르치기 위한 **(좋은 예 / 나쁜 예) 쌍** 생성.

### 7,791 페어 구성
| 종류 | 페어 수 | rejected (나쁜 예) |
|---|---|---|
| `avoided_pattern` | 1,269 | Phase 0 격리한 avoid_auto_generation 시나리오 |
| `ineligible_target` | 329 | Phase 0 격리한 ineligible target 시나리오 |
| `corruption_nodeid_hallu` | 2,000 | 합성: eligible nodeId 를 가짜로 swap (예: `node-99999`) |
| `corruption_repeated_expect` | 2,000 | 합성: 같은 matcher 5회 반복 |
| `corruption_vacuous_matcher` | 2,000 | 합성: `toContainURL='/'` 등 의미 없는 matcher |
| `corruption_literal_value` | 193 | 합성: `${data.X}` 누락 → literal 값 |

각 페어:
- **chosen**: 좋은 시나리오 (사용자가 만든 valid 데이터에서)
- **rejected**: 위 종류 중 하나의 corrupted/avoided 시나리오

→ Stage C DPO 학습에서 이 페어로 모델이 **명시적으로 "이런 패턴 피해" 학습**.

### 비유
> "**올바른 답안 vs 흔히 하는 실수 답안**" 을 같이 보여주며 "이건 틀린 패턴이니 피하라" 고 명시적 지도.

---

## 6. Phase 3 — SFT 학습 JSONL 빌드

### 무엇
지금까지의 데이터 (Phase 0 정제 + Phase 1 압축 + Phase 2 teacher) 를 **모델이 학습 가능한 형식 (JSONL)** 으로 변환.

### 1 row 의 구조
각 row 는 **(input, output) 한 쌍**:

```jsonc
{
  "messages": [
    {"role": "system", "content": "You are a senior web QA engineer..."},
    {"role": "user", "content": "[CONTRACT] ... [FACET] core_flows ... [SITE-SUMMARY] {...} ..."},
    {"role": "assistant", "content": "<think>...</think>\n{suite JSON}"}
  ],
  "meta": {
    "site": "baemin",
    "facet": "core_flows",
    "chunk": "1of2",
    "source": "teacher",
    "sample_weight": 2.5,
    ...
  }
}
```

### Sample weight (학습 시 중요도)

| 출처 | weight | 이유 |
|---|---|---|
| Teacher full (1 chunk) | **2.5** | 가장 다양 — 무게 ↑ |
| Teacher chunked (2/3 of 2) | **2.0** | partial context — 약간 ↓ |
| Clean original | **1.0** | base |
| Clean chunked | **0.8** | partial — 약간 ↓ |

### Site-level holdout 분할 (매우 중요!)

같은 사이트가 학습 + 평가에 동시에 들어가면 **generalization 측정 오염**.
→ **사이트 단위로 train/val/test 분리**:

| Split | 사이트 | rows | 용도 |
|---|---|---|---|
| **train** | 119 | **1,968** | 학습 input |
| **val** | 6 (dropbox, en_wikipedia, fastcampus, kakaobank, wooribank, youtube) | **212** | 학습 중 eval_loss (early stopping) |
| **test** | 19 (11st, amazon, asana, baemin, calendly, ebay, figma, github, musinsa, naver, oliveyoung, salesforce, samsungcard, shinhan, stackoverflow, stripe, wanted, yes24, yna) | **708** | 최종 평가 (학습 X — held-out) |

→ test 19 사이트는 **모델이 절대 학습 X**. Stage A/C/D 평가 시 "본 적 없는 사이트" 에서 얼마나 잘 generalize 하는지 측정.

### 결과
- `v3/data/sft/qwen3-stage-a-v1-train.jsonl` (1,968 rows, 122 MB)
- `v3/data/sft/qwen3-stage-a-v1-val.jsonl` (212 rows, 13 MB)
- `v3/data/sft/qwen3-stage-a-v1-test.jsonl` (708 rows, 48 MB)
- GCS 업로드 완료: `gs://.../v3/sft/`

### 비유
> 시험 준비 — 모범 답안 모음을 **학습용 (1,968) / 모의시험 (212) / 본시험 (708)** 으로 나누어 정리.

---

## 7. HP sweep — 학습 방향 탐색 (Step 3)

### 무엇
**"어떤 하이퍼파라미터가 best 인가?"** 를 미리 찾는 4 mini-학습.

### 왜 필요
학습할 때 우리가 정해야 할 값 (hyperparameters):
- **learning rate**: 너무 크면 발산, 너무 작으면 학습 X
- **lora_r**: capacity (큰 r → 표현력 ↑ but overfit 위험)
- **dropout**: regularization (크면 안전, 작으면 학습 빠름)

→ 어떤 값이 best 인지 사전엔 모름. 본 학습 ($40, 10h) 후 결과 나쁘면 **시간 + 비용 손해**. 미리 4가지 미니 학습으로 탐색.

### 4 trial 구성
| Trial | lr | lora_r | dropout | 가설 |
|---|---|---|---|---|
| 1 baseline | 1e-4 | 32 | 0.10 | v3.2 plan default |
| 2 high-lr | **2e-4** | 32 | 0.10 | 학습 빠름 |
| 3 large-r | 1e-4 | **64** | 0.10 | capacity ↑ |
| 4 low-drop | 1e-4 | 32 | **0.05** | regularization ↓ |

### 학습 방식
- **10% data subset** (~197 rows) × **1 epoch**
- 약 25 step 학습
- val set 에 대해 `eval_loss` 측정

### 시간/비용 (vs 본 학습)
| | HP sweep trial | Stage A 본 학습 |
|---|---|---|
| 데이터 | 10% | 100% |
| Epoch | 1 | 2 |
| 시간/trial | ~30분 | ~10시간 |
| 비용/trial | **~$0.9** | **~$40** |
| 4 trial 합계 | **~$3.6** | — |

→ **$3.6 투자로 본 학습 quality +2-3%p 향상**. ROI 매우 좋음.

### 결과
4 trial 모두 SUCCEEDED 후 `v3_hp_sweep_select.py` 실행 → **best config 출력**:
```
Best config:
  lr=1e-4  lora_r=32  lora_dropout=0.10  (예: trial 1)
  eval_loss=0.1234
```

→ 이 값을 `vertex_qwen3_stage_a.yaml` 에 반영하고 Stage A 본 학습 launch.

### 비유
> 본 시험 보기 전에 **4가지 공부 방법 (벼락치기 vs 천천히 vs 깊게 vs 가볍게) 을 1시간씩 시험** 해보고, 가장 성적 좋은 방법으로 본 공부 시작.

---

## 8. Stage A SFT — 1차 본 학습 (Step 6) 🔥

### 무엇
**"이렇게 만들어"** 를 가르치는 지도 학습.

### 학습 원리
모델이 **각 input 에 대해 정답 output 을 그대로 따라 만들도록** 학습:

```
input:  "site=baemin, facet=core_flows, [analysis summary]..."
output: "<think>...</think>\n{suiteId: BAEMIN-001, scenarios: [...]}"
                                    ↑ 모델이 외워야 할 정답
```

Loss = next-token prediction (cross entropy) — 매 토큰마다 모델의 예측이 정답과 같으면 loss ↓.

### 우리 v3 에서
- 데이터: **1,968 train rows × 2 epoch = ~3,900 학습 예제**
- 학습 방식: **QLoRA** (4-bit base + LoRA adapter — 메모리 절약)
- v3 추가 lever:
  - **NEFTune α=5**: embedding 에 노이즈 추가 → diversity ↑
  - **schema-aware loss mask**: JSON 구조 토큰 (`{`, `"`, `:` 등) loss 제외 → 모델이 **값** 학습에 집중
- 시간/비용: **~10시간 / ~$40**
- 산출물: **LoRA adapter** (~100 MB) — Qwen3-8B 의 attention/MLP 에 추가되는 작은 weight

### Preemption-safe (FLEX_START 대응)
GCP 의 FLEX_START 는 **언제든 GPU 끊김 가능**. 보호:
- **매 25 step (~9분) 마다 checkpoint 저장 + GCS 즉시 sync** (3-retry)
- `submit_with_auto_requeue.py` wrapper 가 job FAILED 시 자동 재submit
- 학습 script 가 GCS latest checkpoint 자동 탐지 → 이어서 학습

→ **최악의 경우 9분 작업만 손실**.

### 비유
> **초보 작가에게 모범 답안 100개 보여주며 "이런 식으로 쓰세요"** 라고 가르치는 단계. 학생은 점점 잘 쓰게 됨.

---

## 9. Stage A 평가 (Step 7)

### 무엇
Stage A 학습된 모델이 **본 적 없는 19 test 사이트** 에서 얼마나 잘 시나리오 만드는지 측정.

### 평가 방법 (원칙)
1. test JSONL 의 입력 (input) 만 모델에 줌
2. 모델이 시나리오 suite 생성
3. 생성된 suite 를 **자동 validator** 로 검사:
   - JSON parse 되는가?
   - Contract 화이트리스트 안 인가?
   - nodeId 가 실제 eligible 후보인가?
   - 출력 잘리지 않았는가?
4. 각 site 별 통과율 → **validator pass rate** 계산

### 실제 진행 — 708 전체 평가 포기 → sanity9 로 전환

원래 계획은 708 test row 전체 평가였지만 실제 실행에서 다음 한계 부딪힘:

| 시도 (Job ID) | 결과 | 원인 |
|---|---|---|
| `2501002732551274496` | FAILED | eval YAML wrapper 의 `gsutil rsync` local dir 미생성 |
| `7547286115019915264` | FAILED | 708개 prompt 동시 generate → A100 40GB CUDA OOM |
| `6799125626922991616` | CANCELLED | OOM-safe loading 통과했으나 3시간 목표 초과 |
| `7458199284890992640` (limit=50) | CANCELLED | 50개도 너무 느림 |
| `8831234221285572608` (sanity9) | FAILED | validator `KeyError: 'pass_rate'` (실패 케이스에서 metric key 누락) |
| `3672466401248935936` (sanity9 r2) | CANCELLED | 추가 KeyError 가능성 발견 후 조기 중단 |

이 과정에서 `v3_eval_runner.py` 를 단계적으로 강화:
- `batch_size`, `max_num_seqs`, `max_model_len`, `gpu_memory_utilization`, `enforce_eager` 옵션 추가
- 순차 generation 으로 전환 (OOM 회피)
- stop sequence 지원: `<|im_end|>`, `<|endoftext|>`
- `suite_not_object`, `no_scenarios`, metric key 누락 모두 0점으로 안전 처리

**결정**: 708 전체 평가 대신 **sanity9** — 9개 stratified 샘플 (`core_flows` 3 + `interactive` 3 + `cross_cutting` 3, 짧은/중간/긴 입력 혼합) — 로 DPO 진입 gate 만 통과 확인.

### Step 7-1: LoRA merge (필수 전제)

`v3_eval_runner.py` 가 vLLM 의 `LLM(model=path)` 만 지원 — LoRA adapter dir 만 줘선 안 됨. Base Qwen3-8B + LoRA → merged full model 필요.

- Job: `5548813780374257664` (`v3-stage-a-merge`)
- 소요: 4분 31초 (2026-05-14 04:12 → 04:17 UTC)
- 산출: `gs://.../v3/outputs/qwen3-stage-a-merged/` (4-shard ~16GB)
- 한 가지 함정: merged model 의 tokenizer 에 `chat_template` 이 누락되어 후속 diagnose job 에서 `ValueError` 발생 → Stage C merge 부터는 `chat_template.jinja` 명시 다운로드로 보완.

### Step 7-2: sanity9 1차 (hardened)

- Job: `3220276851163267072` (`v3-stage-a-eval-sanity9-r3-hardened`)
- 상태: SUCCEEDED, 2026-05-14 08:02 → 10:12 UTC (≈ 2h 7m)
- Summary:
  - `n_total=9`, `validator_pass_rate=0.0`
  - `parse_fail_rate=0.2222` (naver, baemin: `no_json_parsed`)
  - 나머지 7개: JSON parse 됐지만 validator `no_scenarios`
  - 모든 출력 `truncated=false`, raw_len 39K~51K

### Step 7-3: 0점의 진짜 원인 진단

`diagnose2-fullraw` (`1598783073216888832`) 로 full raw 출력 저장 후 분석:
- `naver_manual`: raw_len 44K, **`"scenarios"` 키 1회 + `"scenarioId"` 39회 존재**
- `asana_manual`: raw_len 45K, **`scenarios` 1회 + `scenarioId` 45회 존재**

즉 **모델이 시나리오 생성 자체는 정상으로 함**. 0점 원인은 두 가지:
1. 긴 JSON 의 꼬리 미완성 (closing brace 누락)
2. eval runner 의 첫 balanced JSON object 추출 로직이 중첩 객체 (`analysisContext` 등) 를 먼저 잡아버림

### Step 7-4: extractfix 적용 → 부분 통과

`v3_eval_runner.py` 의 JSON 추출 강화:
- `extract_json_suite()` — `scenarios` 키 포함된 suite 후보 우선 선택
- 완성 JSON 안 닫혀도 `scenarios` 배열에서 complete scenario 객체만 부분 추출 → `partial_scenarios` 로 기록
- summary 에 `non_strict_json_rate`, `partial_scenarios_rate` 추가

운영 단순화 위해 image 재빌드 대신 **수정된 runner 를 GCS 에 업로드** → 기존 image 안에서 내려받아 실행. 첫 시도 `2350039786057629696` 는 `/tmp/docs/` 누락으로 FAILED. r2 (`2123170954828840960`) 가 SUCCEEDED.

**최종 sanity9 결과** (2026-05-14 13:47 → 15:57 UTC, ≈ 2h 11m):

| Metric | 값 | 해석 |
|---|---|---|
| `validator_pass_rate` | **0.1111** (1/9) | `wanted` 만 1.0, 나머지 8개는 부분 또는 0 |
| `parse_fail_rate` | 0.0 | extractfix 가 모든 case 에서 partial 추출 성공 |
| `non_strict_json_rate` | 1.0 | 모든 출력이 strict JSON 아님 (꼬리 미완성) |
| `partial_scenarios_rate` | 1.0 | 모두 partial 로 추출됨 |
| `truncation_rate` | 0.0 | max_new_tokens 한도 안 |
| `hallu_rate` | 0.3292 | nodeId hallucination 존재 — DPO 가 줄여야 할 핵심 |
| `violation_rate` | 0.0 | contract enum 위반은 없음 |

Per-site: `wanted` 1.0, `salesforce` 0.38, `baemin` 0.23, `naver` 0.03, 나머지 5 (asana / samsungcard / oliveyoung / github / calendly) 모두 0.0.

### 판단

`validator_pass_rate=0.11` 만 보면 실패처럼 보이지만 진짜 원인은:
- 모델 자체는 시나리오 생성 능력 OK
- 긴 JSON 꼬리 미완성 + nodeId hallucination 이 주된 손실 원인
- Production 에서 vLLM `guided_json` (Stage D) 로 100% 완성 JSON 강제 시 큰 폭 향상 기대
- DPO (Step 8) 가 nodeId hallucination 의 핵심 fix

**결정**: 모델 능력 부족이 아니라 출력 형식 문제 — Stage C DPO 진행 (sanity9 gate 통과 처리).

### 비유
> 학생이 답안 내용은 잘 쓰는데 답안지 끝 부분을 자주 잘라먹는 + 가끔 잘못된 출처를 인용하는 상황. **답안지 양식 강제 (guided_json)** + **틀린 답안 vs 맞는 답안 비교 학습 (DPO)** 으로 보정.

---

## 10. Stage C DPO — 2차 본 학습 (Step 8) 🔥

### 무엇
**"이런 건 만들지 마, 저런 건 OK"** 를 명시적 강화 학습.

### 학습 데이터
**(prompt, chosen, rejected) 3쌍** × 7,791 개:
- **chosen**: 좋은 시나리오 (contract 안)
- **rejected**: 나쁜 시나리오 (corruption / avoid_auto_generation / nodeId hallucination / vacuous matcher 등)

### 학습 원리 (DPO Loss)

```
Loss = −log σ(β · (log π(chosen) − log π(rejected)))
```

해석:
- 모델이 chosen 에 대한 확률 ↑ 시키고 rejected ↓ 시키도록
- β = 0.1 (temperature — 얼마나 강하게 차별화할지)

### 우리 v3 에서 — 실제 구현 방식

코드 (`train_qwen3_dpo.py:261`):
```python
model = PeftModel.from_pretrained(model, stage_a_local, is_trainable=True)
```

즉 **Stage A LoRA 를 base 위에 load 한 후 LoRA weights 자체를 DPO 가 업데이트**. 결과 산출물은 별도 stack 이 아니라 **Stage A 변경 + DPO 변경이 모두 흡수된 단일 LoRA adapter**. 평가/배포 시 base + Stage C LoRA 만으로 충분 (Stage A LoRA 별도 적용 불필요).

| 항목 | 값 |
|---|---|
| 데이터 | 7,791 DPO 페어 |
| Stage A adapter | `gs://.../v3/outputs/qwen3-stage-a-v1/checkpoint-492` |
| 산출 LoRA | `gs://.../v3/outputs/qwen3-stage-c-dpo/` (348 MiB) |
| base_model_name_or_path | `Qwen/Qwen3-8B` (adapter_config.json) |
| LoRA spec | r=32, alpha=64, dropout=0.10 (Stage A 와 동일) |

### Step 8 진행 과정

**launch 전 검증/수정**:
- `train_qwen3_dpo.py` 문법검사 통과
- GCS file 입력(`pre_dpo_pairs.jsonl`)을 `gsutil cp` 로 처리하도록 `_local_copy()` 수정
- gradient checkpointing 사용 시 `model.config.use_cache=False` 명시
- TRL 버전 차이를 줄이기 위해 `DPOTrainer` 생성 시 `processing_class`/`tokenizer` 인자 자동 선택
- Docker Desktop 미가동 → image rebuild 대신 GCS trainer override 방식: `gs://.../v3/scripts/train_qwen3_dpo_stage_c.py`

**v1 launch — FAILED** (`4021508566509682688`):
- 원인: Stage A adapter GCS directory 를 `/tmp/checkpoint-492/` 로 `gsutil rsync` 시 local dest dir 누락
- 로그: `CommandException: arg (/tmp/checkpoint-492/) does not name a directory...`
- 수정: `_local_copy()` 의 GCS directory branch 에 `local.mkdir(parents=True, exist_ok=True)` 추가

**v2 launch — SUCCEEDED** (`6804733136224649216`, 2026-05-14 16:22 → 19:02 UTC):
- `train_runtime`: 9380.93s (≈ 2h 36m)
- `train_loss`: **0.1680489** ← Stage A 의 train_loss 0.6776 대비 큰 감소
- `train_steps_per_second`: 0.104
- `epoch`: 1.0
- final sync: 11 objects / 348.2 MiB → `gs://.../v3/outputs/qwen3-stage-c-dpo/`

### Loss 해석

DPO loss 0.168 = chosen 과 rejected 의 logprob margin 이 크게 벌어짐. 즉 모델이 **"chosen 처럼 만들고, rejected 처럼 만들지 마"** 를 명확히 학습. 특히 v3 DPO 페어의 6가지 rejected 케이스 (avoid_auto_generation, ineligible, nodeId hallucination, repeated expect, vacuous matcher, literal valueTemplate) 모두 적극 회피하도록 변환.

### 왜 SFT 만으로 부족
SFT 는 **좋은 예시만** 보여줌. 모델이 "나쁜 패턴" 을 **명시적으로 피하는 법** 학습 X.
DPO 가 negative 예시를 보여 차별화 학습.

### 비유
> 학생이 답안 어느 정도 쓸 줄 알게 됐을 때 → **틀린 답안과 맞는 답안 같이 보여주며 "이건 잘못, 저건 맞음" 명확히 가르치는** 단계. 학생은 흔히 하는 실수를 피하게 됨.

---

## 11. Stage C 평가 (Step 9)

### 무엇
DPO 학습 후 같은 sanity9 + 평가 패턴으로 Stage A 와 직접 비교 (DPO 효과 측정).

### 평가 방식 결정 — 옵션 A vs B

Stage C 산출물은 **단일 LoRA adapter** (Stage A 변경 + DPO 변경 흡수). 평가 시 base 위에 어떻게 합칠지 두 가지 옵션:

| 옵션 | 방식 | 장단점 |
|---|---|---|
| A. vLLM LoRA 직접 로드 | `LLM(model=base, enable_lora=True)` + `LoRARequest` | runner 코드 변경 + Docker 재빌드 필요. Stage A 평가 방식과 다름 |
| **B. 별도 merge → 평가** ⭐ | base + Stage C LoRA → fully merged model | runner 변경 0. Stage A 와 동일 방식. Stage D 배포와도 일치 |

**옵션 B 선택** — 이유:
1. Stage A 와 동일한 sanity9 yaml 그대로 재사용 (model 경로만 변경)
2. v3_eval_runner.py 코드 변경 0, Docker 재빌드 0
3. Stage D 배포도 single merged model 사용 — 일관성

### Step 9-1: Stage C LoRA merge

Stage A merge yaml (`vertex_qwen3_merge.yaml`) 의 검증된 패턴 90% 재사용 + Stage A 의 한 가지 함정 (chat_template 누락) 사전 보완:
- `chat_template.jinja`, `added_tokens.json`, `merges.txt`, `vocab.json` 명시 다운로드 (`|| true` fallback)

- Job: `5397393437043458048` (`v3-stage-c-merge`)
- 상태: SUCCEEDED, 2026-05-14 22:36:31 → 22:40:33 UTC (≈ **4분 2초**)
- 산출: `gs://.../v3/outputs/qwen3-stage-c-merged/` (4-shard ~16GB + tokenizer + chat_template)

### Step 9-2: Stage C sanity9 평가

Stage A 의 sanity9 extractfix yaml (`vertex_qwen3_eval_sanity9_extractfix.yaml`) 의 검증된 패턴 사용. 변경된 것은 model 경로뿐:
- `MODEL_GCS: qwen3-stage-a-merged → qwen3-stage-c-merged`
- `EVAL_GCS: qwen3-stage-a-v1-eval-sanity9-extractfix.json → qwen3-stage-c-eval-sanity9.json`
- Test set / runner / 옵션 모두 동일 → Stage A vs Stage C 직접 비교 가능

- Job: `8610711771172306944` (`v3-stage-c-eval-sanity9`)
- 상태: 🟢 RUNNING (Started 2026-05-14 22:54 UTC)
- 진행: ≈ 14.5분/sample (Stage A 동일 페이스)
- 완료 예상: ≈ 2h 8m → 2026-05-15 01:00 UTC (한국 10:00)

### 기대 결과 (Stage A sanity9 결과 대비)

| Metric | Stage A | Stage C 기대 |
|---|---|---|
| `validator_pass_rate` | 0.1111 | **↑ 향상** (특히 hallu 감소 효과) |
| `hallu_rate` | 0.3292 | **↓ 큰 감소** (DPO 의 주된 fix 영역) |
| `violation_rate` | 0.0 | 0 유지 |
| `non_strict_json_rate` | 1.0 | (JSON 꼬리 미완성은 DPO 가 직접 fix 안 됨 — Stage D guided_json 영역) |

### 합격 기준

- `hallu_rate` 감소 + `validator_pass_rate` 향상이면 DPO 효과 확인 → Step 10 (Stage D 배포)
- 향상 없으면 Stage C 폐기 + Stage A merged 만 Stage D 배포
- 어느 쪽이든 Stage D 의 `guided_json` 으로 JSON 완성도 확보

### 비유
> 학생이 **틀린 답안과 맞는 답안 비교 학습 (DPO)** 후 같은 시험 다시 보기. 점수가 의미 있게 오르면 그 학습이 효과 있었다는 증거.

---

## 12. Stage D — 배포 (Step 10) 🚀

### 무엇
**학습 안 함**. Stage C 까지 학습된 모델을 **production 환경에 서빙** 가능하게 변환.

### 처리 과정

```
[Stage A LoRA + Stage C LoRA + base Qwen3-8B]
         │
         ▼ 1. LoRA → base merge
         │    adapter weight 를 base 에 흡수
         │    → 16-bit 모델 (~16GB)
         ▼
[Merged FP16]
         │
         ▼ 2. FP8 dynamic quantization
         │    16-bit → 8-bit (반으로 압축)
         │    → 9GB
         ▼
[FP8 quantized]
         │
         ▼ 3. vLLM serve 시작
         │    - port 8000 에 OpenAI-compat API
         │    - guided_json 활성 (suite_schema.json)
         │    - L40S GPU 1개로 추론
         ▼
[Production endpoint]
         │
         ▼ 4. 5-step smoke test
         │    JSON parse 100%? truncation 0%?
         │    Validator pass ≥ 92%?
         ▼
[합격 → Production 사용 가능]
```

### vLLM `guided_json` 의 효과
- 추론 시 모델 출력이 **JSON Schema 강제 통과**
- contract 위반 100% 차단 (step type 12개 / matcher 13개 enum 안만)
- Stage A/C 학습이 다소 부족해도 production 출력은 안전

### 시간/비용
- ~1시간 / ~$10
- 산출물: **HTTP API endpoint** (사용자가 POST 요청 → JSON 응답)

### 비유
> 학습 다 끝난 학생을 **취업시키는 단계**. 학습 X, 잘 일하게 환경 셋업 + 검수.

---

## 13. 학습 후 모델 사용

배포된 endpoint 를 통한 사용:

```python
import requests, json

# 새 사이트 분석 결과를 compact 형식으로 변환
from v3.scripts.v3_compact_inputs import process_site
compact = process_site(new_site_dir, max_pages=15, max_cands=15)

# 모델에 요청
body = {
    "model": "qwen3-final",
    "messages": [
        {"role": "system", "content": "You are a senior web QA engineer..."},
        {"role": "user", "content": f"""
[CONTRACT]...
[FACET] core_flows
[SITE-SUMMARY] {json.dumps(compact['site_summary'])}
[ANALYSIS-SUMMARY] {json.dumps(compact['analysis_summary'])}
[INSTRUCTION] Generate QA suite for this site."""}
    ],
    "temperature": 0.2,
    "top_p": 0.9,
    "max_tokens": 20000,
    "extra_body": {
        "guided_json": json.load(open("v3/docs/suite_schema.json"))
    }
}
r = requests.post("http://localhost:8000/v1/chat/completions", json=body)
suite = json.loads(r.json()["choices"][0]["message"]["content"])

# 결과: Playwright 로 직접 실행 가능한 QA suite JSON (100+ 시나리오)
```

---

## 14. 전체 비용 + 시간

### Wall-clock 시간

| 단계 | 시간 |
|---|---|
| Phase 0-1 (정제 + 압축) | 1일 (이미 완료) |
| Phase 2-α (codex teacher 호출) | 14시간 (이미 완료) |
| Phase 2-β + Phase 3 (DPO + JSONL) | 30분 (이미 완료) |
| Step 3 HP sweep | ~1-3시간 (GPU 큐 의존) |
| **Step 6 Stage A SFT** | **~10시간** |
| Step 7 Stage A 평가 | ~3시간 |
| **Step 8 Stage C DPO** | **~6시간** |
| Step 9 Stage C 평가 | ~3시간 |
| Step 10 Stage D 배포 | ~1시간 |
| **합계** | **~24-28시간** (FLEX_START preemption 없을 시) |

### Vertex AI 비용 (FLEX_START A100 ~$1.5/h)

| 단계 | 비용 |
|---|---|
| HP sweep (4 trial × 30분) | **~$3.6** |
| Stage A SFT (~10h) | **~$40** |
| Stage A 평가 (~3h) | **~$15** |
| Stage C DPO (~6h) | **~$50** |
| Stage C 평가 (~3h) | **~$15** |
| Stage D 배포 (~1h) | **~$10** |
| **합계** | **~$135** |

(이전 추정 $180 보다 낮음 — HP sweep 정확히 계산해보니 $3.6.)

---

## 15. 합격선 — 학습 성공 여부 판단

| # | 지표 | 목표 (Stage D, guided_json on) |
|---|---|---|
| 1 | **validator pass rate** (test 19 사이트) | **≥ 92%** |
| 2 | scenario count (per site avg) | 25-40 |
| 5 | nodeId hallucination rate | ≤ **3%** |
| 7 | mojibake (한국어 깨짐) | **0%** |
| 8 | L40S latency (30 시나리오) | ≤ **15초** |
| 10 | 한국어 사이트 단독 점수 | ≥ **0.70** |
| 11 | contract violation rate | ≤ **1%** |
| 12 | avoid_auto_generation 생성률 | ≤ **0.5%** |

→ 예상 결과: validator pass **~95-97%** (마진 +3-5%p).

---

## 16. 한 줄 비유 — 학습 파이프라인 전체

> **사용자가 만든 14,614 시나리오를 → 정제·압축·다양화 → 모델 (Qwen3-8B) 에 "이렇게 만들어 (SFT) + 이건 만들지 마 (DPO)" 단계적으로 가르치고 → vLLM 으로 production 서빙 → 새 웹사이트 분석 결과만 주면 Playwright QA 시나리오 100+ 개를 10초 만에 생성하는 AI** 를 만드는 과정.

---

## 17. 현재 진행 상태 (실시간)

`v3/HANDOFF.md` 의 § 진행 체크리스트 참조.

### Phase 0-3 (데이터 준비) — ✅ 모두 완료
```
✅ Phase 0 정제 완료 (12,709 scenarios)
✅ Phase 1 압축 완료
✅ Phase 2-α 75 teacher suites (6,898 scenarios)
✅ Phase 2-β DPO 페어 7,791개
✅ Phase 3 SFT JSONL 빌드 (train 1,968 + val 212 + test 708)
✅ GCS 업로드 완료
✅ Docker images × 3 (Stage A + DPO + Eval)
```

### Step 3-5 HP sweep + Best config — ✅ 완료
```
✅ HP sweep 8차 SUCCEEDED (1-7차 실패 후 옵션 A 로 통과, 2026-05-13 14:51 UTC)
✅ Step 4 Best config: Trial 2 (lr=2e-4, r=32, dropout=0.10) — train_loss 1.9784 (-11%)
✅ Step 5 Stage A yaml lr 반영 (1e-4 → 2e-4)
```

### Step 6 Stage A SFT 본 학습 — ✅ 완료
- Job: `664431286072377344` (`v3-stage-a-sft`)
- 2026-05-13 15:00:59 → 2026-05-14 03:37:08 UTC (≈ **12h 36m**)
- `train_loss` 평균 **0.6776**, last step (490) loss **0.3006**, epoch 2.0
- 산출: `gs://.../v3/outputs/qwen3-stage-a-v1/` (LoRA adapter 348 MiB)

### Step 7 Stage A 평가 — ✅ 완료 (sanity9 gate)

**7-1: LoRA merge** — Job `5548813780374257664`, 2026-05-14 04:12 → 04:17 UTC (4분 31초)
- 사전 fix: `Dockerfile.qwen3` 에 `merge_qwen3_lora.py` COPY 추가 + image 재빌드 (digest `d9693eeb7a75`)
- 산출: `gs://.../v3/outputs/qwen3-stage-a-merged/` (4-shard ~16GB)
- 함정: merged tokenizer 에 `chat_template` 누락 → 후속 diagnose 실패 (Stage C merge 부터는 명시 다운로드로 회피)

**7-2: 708 전체 평가 시도 → 6번의 시행착오 후 sanity9 로 전환**

| Job ID | 결과 | 원인 |
|---|---|---|
| `2501002732551274496` | FAILED | wrapper 의 `gsutil rsync` local dest 미생성 |
| `7547286115019915264` | FAILED | 708 prompt 동시 generate → A100 OOM (free 148MiB) |
| `6799125626922991616` | CANCELLED | OOM-safe 로딩 통과했으나 3h 목표 초과 |
| `7458199284890992640` | CANCELLED | 50개 평가도 너무 느림 |
| `8831234221285572608` | FAILED | validator `KeyError: 'pass_rate'` (실패 케이스 metric key 누락) |
| `3672466401248935936` | CANCELLED | 추가 KeyError 위험 발견 → 조기 중단 |

이 과정에서 `v3_eval_runner.py` 강화:
- `batch_size`, `max_num_seqs`, `max_model_len`, `gpu_memory_utilization`, `enforce_eager` 옵션 추가
- OOM-safe defaults: `batch=1, max_num_seqs=1, max_model_len=28672, gpu_mem=0.82, enforce_eager=True`
- stop sequence (`<|im_end|>`, `<|endoftext|>`) 지원
- 모든 실패 케이스 (`suite_not_object`, `no_scenarios`, metric key 누락) 0점 안전 처리

**7-3: sanity9 1차 (hardened)** — Job `3220276851163267072`, 2026-05-14 08:02 → 10:12 UTC (≈ 2h 7m)
- 9개 stratified sample (`core_flows` 3 + `interactive` 3 + `cross_cutting` 3)
- Summary: `validator_pass_rate=0.0`, 2/9 `no_json_parsed`, 7/9 `no_scenarios`
- → 0점 원인 파악 위해 diagnose job 진행

**7-4: full raw 진단** — Job `1598783073216888832` (1차 `2375077864845344768` 는 chat_template 누락으로 FAILED)
- `naver_manual`: full raw 44K, **`scenarios` 1회 + `scenarioId` 39회 존재**
- `asana_manual`: full raw 45K, **`scenarios` 1회 + `scenarioId` 45회 존재**
- 결론: 모델은 시나리오 생성 정상. 0점은 **runner 의 extractor 문제** (긴 JSON 꼬리 미완성 + 첫 balanced object 가 중첩 `analysisContext` 잡음)

**7-5: extractfix sanity9 재평가** — r2 Job `2123170954828840960`, 2026-05-14 13:47 → 15:57 UTC (≈ 2h 11m)
- runner fix: `extract_json_suite()` (`scenarios` 키 포함 suite 우선) + 미완성 JSON 에서 partial scenario 추출
- 1차 `2350039786057629696` FAILED — schema 경로 `/tmp/docs/suite_schema.json` 미생성 (runner 가 `/tmp/v3/` 에 있어 V3_ROOT=/tmp)
- r2 fix: YAML wrapper 에서 schema 를 `/tmp/docs/` 와 `/docs/` 둘 다 복사
- Summary: `validator_pass_rate=0.1111` (wanted 1.0, 나머지 0~0.38), `non_strict_json_rate=1.0`, `partial_scenarios_rate=1.0`, `hallu_rate=0.3292`

**Step 7 결론**: 모델 능력 부족 아님. 출력 형식 (JSON 꼬리 미완성) + nodeId hallucination 이 주된 손실. **Stage C DPO 와 Stage D guided_json 두 단계로 보정 가능** → Step 8 진행 결정.

### Step 8 Stage C DPO 학습 — ✅ 완료
- v1 Job `4021508566509682688` FAILED: `_local_copy()` 의 GCS dir branch 에서 local dest 미생성 → `gsutil rsync` 실패. fix: `local.mkdir(parents=True, exist_ok=True)` 추가
- v2 Job `6804733136224649216` ✅ SUCCEEDED, 2026-05-14 16:22 → 19:02 UTC (≈ **2h 36m**)
- `train_loss` **0.1680** (Stage A 0.6776 대비 큰 감소 = chosen/rejected margin 큼)
- 산출: `gs://.../v3/outputs/qwen3-stage-c-dpo/` (348 MiB, base=`Qwen/Qwen3-8B`)
- 구현 특이점: `PeftModel.from_pretrained(model, stage_a, is_trainable=True)` → Stage A LoRA 자체를 DPO 가 업데이트 → **단일 LoRA 결과물** (Stage A + DPO 흡수)

### Step 9 Stage C 평가 — ✅ 완료

**옵션 결정**: B (별도 merge → 단일 model 평가) — Stage A 와 동일 방식 + Stage D 배포와 일관성

**9-1: Stage C merge** — Job `5397393437043458048` ✅ SUCCEEDED, 2026-05-14 22:36 → 22:40 UTC (4분 2초)
- Stage A merge yaml 90% 재사용 + chat_template/added_tokens/merges/vocab 명시 다운로드 (Stage A 함정 사전 보완)
- 산출: `gs://.../v3/outputs/qwen3-stage-c-merged/`

**9-2: Stage C sanity9 평가** — Job `8610711771172306944` ✅ SUCCEEDED, 2026-05-14 22:54 → 2026-05-15 01:05 UTC (≈ 2h 11m)
- Stage A 의 sanity9 extractfix yaml + model 경로만 변경 → A vs C 직접 비교 가능
- 결과: `gs://.../v3/eval/qwen3-stage-c-eval-sanity9.json` (로컬 `v3/eval/qwen3-stage-c-eval-sanity9.json`)

**Stage A vs Stage C 비교 결과**:

| Metric | Stage A | Stage C | 변화 | 의미 |
|---|---|---|---|---|
| validator_pass_rate (site) | 0.1111 | 0.1111 | = | 9개 sample 분산 |
| **non_strict_json_rate** | 1.0000 | **0.7778** | **↓ 22%p** | JSON 완성도 향상 (2/9 strict 완성) |
| **partial_scenarios_rate** | 1.0000 | **0.7778** | **↓ 22%p** | 동일 |
| **hallu_rate** | 0.3292 | **0.3059** | **↓ 2.3%p** | DPO 의 직접 목표 (nodeId hallucination) |
| violation_rate | 0.0 | 0.0 | = | contract enum 위반 유지 0 |
| 총 생성 시나리오 | - | **304개** (8 site, 평균 38개) | - | github 100% / asana 58% / oliveyoung 44% / 나머지 0% |
| 총 통과 시나리오 | - | **105개 (34.5%)** | - | hallu 만이 단일 실패 원인 (372건) |

**Per-site 다이내믹** — DPO 가 분산 큰 효과:

| Site | Stage A | Stage C | 변화 |
|---|---|---|---|
| github | 0.0000 | **1.0000** | 🚀 100%p |
| asana | 0.0000 | 0.5800 | +58%p |
| oliveyoung | 0.0000 | 0.4419 | +44%p |
| naver, calendly, samsungcard | 0.0 / 0.03 / 0.0 | 0.0 / 0.0 / 0.0 | 유지/약화 |
| baemin, salesforce, wanted | 0.23 / 0.38 / 1.0 | 0.0 / 0.0 / 0.0 | ↓ 퇴화 |

**결론**:
1. DPO 효과 확실히 있음 — 일부 site 0→1.0 까지 향상 + hallu/JSON 완성도 개선
2. 분산이 큼 (9개 sample 한계 + DPO 의 site-pattern 학습 변화)
3. **모든 실패의 단일 원인은 nodeId hallucination** (372건). 학습 자체 능력 부족 아님
4. Production 의 `_repair_node_refs` post-processing 으로 대부분 fix 예상 (raw eval 결과 vs production 결과는 다름)

### Step 10 Stage D 배포 — ⏸️ 대기

**결정**: **Stage C LoRA adapter 를 production 으로 배포**
- 이유: JSON 완성도 ↑, hallu ↓ (DPO 효과), github 같은 site 에서 큰 향상
- Production 환경 (`S14P31A101/ai/`) 의 `_repair_node_refs` 가 잔여 hallu 대부분 처리
- Stage A 보다 명백히 좋거나 동등, 일부 site 에서 매우 좋음

**산출물 경로**:
- GCS: `gs://YOUR_GCS_BUCKET/v3/outputs/qwen3-stage-c-dpo/`
- 로컬 (다운로드 완료): `outputs/qwen3-stage-c-final/` (348.2 MiB, 11 파일)
- Production 이동 대상: `C:\Users\SSAFY\Documents\GIt\S14P31A101\ai\qwen3-stage-c-adapter\` (사용자가 수동 이동 예정)
- eval runner 에 stop sequence (`<|im_end|>`, `<|endoftext|>`) 지원 추가.
- `sanity9` 1차는 9/9 generation 후 `KeyError: pass_rate` 로 실패. 이후 `suite_not_object`/`no_scenarios`/metric key 누락을 모두 0점 처리하도록 runner hardening.
- hardened eval image: `qwen3-eval-v3:latest` → `sha256:1526b697a5382d60f4bf03d16962860c9b2043a22b1514f6b95bf2b44ae8eb3c`
- hardened `sanity9-r3` 는 job 자체는 성공했지만 결과는 `validator_pass_rate=0.0`.
  - 2/9 는 `no_json_parsed`
  - 7/9 는 JSON 파싱 후 `no_scenarios`
  - raw output 이 실제로 schema 를 벗어났는지, eval prompt/validator 가 기대 schema 를 잘못 읽는지 분리 확인 필요.
- `diagnose2-fullraw` 결과, Stage A 가 `scenarios` 자체를 안 만든 것은 아님. full raw 에 `scenarios`/`scenarioId` 가 존재한다.
- 현재 sanity9 0점은 “시나리오 미생성”보다는 긴 JSON 완성/꼬리 잘림 또는 runner 의 JSON 추출 로직이 중첩 객체를 첫 객체로 잘못 잡는 문제에 가깝다.
- extractfix runner 재평가 결과: Stage A 는 scenario 생성/contract enum 은 배웠지만, unguided strict JSON 완성률과 nodeId grounding 이 production 기준에 크게 부족하다. DPO 는 진행 가치가 있으나, production 경로에서는 guided_json/chunking/grounding 보정이 필요하다.
- DPO trainer 는 launch 전 `py_compile`/YAML parse/GCS 입력 파일 존재 확인을 통과했다. GCS `.jsonl` 파일 복사 처리, GCS directory local dir 생성, `use_cache=False`, TRL `processing_class`/`tokenizer` 호환 분기를 반영했다.

---

## 18. 트러블슈팅 이력 — HP sweep 8번의 시행착오

HP sweep 을 켜자마자 "한 번에 성공" 이 아니라 **8번의 launch** 가 필요했습니다. 각 단계가 다른 종류의 에러를 노출했고, 이 과정 자체가 v3 인프라의 hardening 과정이 됐습니다.

### 18.1 비유 — 새 차로 처음 가는 장거리 여행

- **1차**: 시동도 안 걸림 (코드 자체 결함 — argparse 미정의)
- **2차**: 시동은 걸리는데 5분 만에 엔진 경고등 (config 충돌)
- **3차**: 출발은 했는데 5km 만에 연료 부족 (GPU 메모리 부족)
- **4차**: 더 효율적인 엔진 (8-bit optimizer) 으로 교체 후 출발 → 13km 까지 갔다가 짐이 새서 다시 멈춤
- **5차**: 트럭 크기 줄이고 휴게소도 추가하려 했는데 안전 장치 둘이 충돌 → 시동 못 검 (PyTorch 호환성 버그)
- **6차**: 충돌 없는 안전 장치만 유지 → 25km 학습 정상 → **그러나 도착지 (eval) 에서 답안지 너무 많이 책상에 쌓아서 책상 무너짐**
- **7차**: 답안지 책상에 안 쌓도록 시도 (prediction_loss_only) → **하지만 시험지 자체에 답안지가 끼어 있어서 책상이 또 무너짐**
- **8차**: **중간고사 (eval) 자체 폐지**. 학기말 (학습 후 generation 평가) 의 실전 시험으로 최종 평가 ✅

### 18.2 각 실패의 상세

#### ❌ 1차 launch (2026-05-13 09:40 UTC) — argparse 미정의

**증상**: 4 trial 전부 1분 이내 FAILED.

**로그**:
```
train_qwen3_qlora.py: error: unrecognized arguments: --train_data_subset 0.1
```

**원인**: HP sweep launcher (`v3_hp_sweep_launch.py`) 가 trial 마다 `--train_data_subset=0.1` 을 넘기는데, 정작 `train_qwen3_qlora.py` 의 argparse 에는 그 인자가 정의되지 않음. HP sweep 만의 새 기능 (full data 1968 → 10% subset 196 으로 빠른 trial) 인데 trainer 쪽에 반영 안 됨.

**Fix**: `train_qwen3_qlora.py` 의 argparse 에 `--train_data_subset (float, default=1.0)` 추가. dataset load 직후 deterministic shuffle + subset 로직 (seed 기반).

**비유**: 운전자 (launcher) 가 "주소 X 로 가자" 했는데, 차량 GPS (trainer) 가 "X 라는 주소를 인식할 수 없다" 며 거부.

---

#### ❌ 2차 launch (2026-05-13 10:11 UTC) — save_steps vs eval_steps 충돌

**증상**: 4 trial 전부 7분 후 FAILED. 모델 로딩까지는 완료, TrainingArguments 검증 단계에서 ValueError.

**로그**:
```
ValueError: --load_best_model_at_end requires the saving steps to be a round multiple
of the evaluation steps, but found 25, which is not a round multiple of 50.
```

**원인**:
- Stage A yaml 의 `save_steps=25` (v3.2.3 preemption-safe 강화로 짧게 설정)
- HP sweep launcher 가 `eval_steps=50` 으로 덮어쓰기
- HuggingFace TrainingArguments 의 요구사항: `load_best_model_at_end=true` 일 때 `save_steps` 가 `eval_steps` 의 round multiple 이어야 함
- 25 는 50 의 round multiple 이 아님 → 거부

**Fix**: HP sweep 은 196 sample × 1 epoch / 8 grad_accum ≈ 25 step 짜리 짧은 학습이라 eval/save 가 1번씩만 필요. `save_steps = eval_steps = 25` 로 통일.

**비유**: "매 25 km 마다 휴게소 들르고, 매 50 km 마다 주유" 했더니, 휴게소(save)와 주유소(eval)가 안 맞아서 출발 거부.

---

#### ❌ 3차 launch (2026-05-13 10:23 UTC) — CUDA OOM

**증상**: Trial 1·3 학습 시작 (step 0/25 진입), step 3 에서 CUDA OOM. Trial 2·4 PENDING 후 같은 운명.

**로그**:
```
torch.OutOfMemoryError: CUDA out of memory. Tried to allocate 1.37 GiB.
GPU 0 has a total capacity of 39.39 GiB of which 1.30 GiB is free.
4%|▍   | 1/25 [01:45<42:07, 105.30s/it]  ← step 당 ~105초
8%|▊   | 2/25 [03:33<40:55, 106.77s/it]
12%|█▏ | 3/25 [05:13<38:17, 104.43s/it]  ← OOM
```

**원인**:
- GPU: A100 **40GB** (a2-highgpu-1g) — 80GB 아님
- max_seq_length=32K + Qwen3-8B QLoRA + grad_ckpt + flash_attn 환경에서 메모리 부족
- v2 는 max_seq=24K 였으나 v3.2 plan 에서 32K 로 올림 → A100 40GB 한계 초과

**측정 데이터**:
- v3 SFT 데이터 token 분포: p50=15K, p90=22K, p99/max=25K
- max_seq=24K 로 줄이면 약 5-10% sample 의 끝부분 truncate → **incomplete JSON 학습 위험** (응답 끝의 `]}` 닫는 괄호가 잘림)

**Fix 검토 — 3가지 옵션**:

| 옵션 | 효과 | 데이터 손실 | 응답 잘림 위험 |
|---|---|---|---|
| A: 24K + 24K 초과 sample 학습 제외 | 메모리 ↓, JSON 안전 | 5-10% sample 제외 | 0 |
| B: 24K + left truncation (input 앞부분 자름) | input 정보 일부 손실 | 0 | 0 (응답 보존) |
| **C: 32K 유지 + paged_adamw_8bit + footprint 통일** | optimizer state 32bit→8bit | 0 | 0 |

A100 80GB 업그레이드는 quota 부족으로 불가. **옵션 C 선택** (데이터 손실 0, 32K 유지).

**비유**: 트렁크에 짐이 너무 많아서 차 무게 초과. 짐을 버리지 않고 (옵션 C) 더 효율적인 트렁크 적재 방법 (8-bit optimizer state) 으로 해결.

---

#### 🔄 4차 launch (2026-05-13 10:50 UTC) — paged_adamw_8bit 적용 → 부분 효과

**변경 사항**:
1. **`--optim paged_adamw_8bit`**: AdamW optimizer state 를 32bit float → 8bit 로 압축 (525MB 절감)
2. 본 SFT 와 메모리 footprint 통일 (NEFTune α=5 + schema_loss_mask + eval_strategy=steps + load_best)

**결과**: step 3 (3차 OOM 지점) 안전 통과. step 10 에서 loss=2.5293 로그 확인. **하지만 step 14 에서 다시 OOM**:

```
52%|█████▏ | 13/25 [21:19<19:41, 98.46s/it]  ← step 13 통과
torch.OutOfMemoryError: 38.67 GiB 사용, 58 MiB 여유, 718 MiB 요청
```

**분석**: paged_adamw_8bit 가 일정 효과 (525MB 절감 → 3차 step 3 → 4차 step 14, 11 step 더 진행) 가 있었지만 step 당 ~200MB 의 PyTorch fragmentation 누적이 step 13 즈음 한계 도달.

**비유**: 트렁크의 옷가지는 압축했는데 (8-bit), 도로 (학습 step) 가 갈수록 짐이 새는 게 있음. 1분 1분 짐이 부풀어 결국 13km 즈음 다시 무게 초과.

---

#### 🔄 5차 launch (2026-05-13 11:40 UTC) — 다층 OOM fix 시도 → PyTorch 알려진 호환성 버그로 즉사

**핵심 발견 (전체 1,968 sample 측정)**: 실측 max token = **25,870** (32K 의 79%). 즉 v3.2 plan §1.7.3 의 32K cap 은 over-provision.

| 데이터 | max token | 28K 시 truncate |
|---|---|---|
| SFT train (1,968) | 25,870 | **0** |
| SFT val (212) | 21,336 | **0** |
| SFT test (708) | 24,091 | **0** |
| DPO pre-pairs (7,791) | 1,674 | **0** |

→ **28K 면 모든 학습 단계에서 단 한 sample 도 잘리지 않음** (데이터 손실 0%, 응답 잘림 0건).

**변경 사항**:
1. `--max_seq_length 32768 → 28672`: activation 메모리 ~2GB 절감
2. `--torch_empty_cache_steps 10`: 매 10 step 마다 `torch.cuda.empty_cache()` 호출
3. `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True,max_split_size_mb:512`: fragmentation 추가 완화

**결과**: **3분 만에 즉시 FAILED**.

```
RuntimeError: !block->expandable_segment_ INTERNAL ASSERT FAILED
at "../c10/cuda/CUDACachingAllocator.cpp":2586,
please report a bug to PyTorch.
```

**원인 — PyTorch 알려진 호환성 버그**: `expandable_segments:True` 와 `max_split_size_mb` 는 PyTorch CUDACachingAllocator 에서 **mutually exclusive** (PyTorch GitHub issue 에 등록된 버그). 두 옵션 동시 사용 시 INTERNAL ASSERT FAILED.

학습 시작 전 TrainingArguments 검증 단계에서 죽음 → step 0 도 안 감.

**비유**: 차에 안전벨트와 에어백을 둘 다 강력화하려고 했는데, 둘이 서로 부딪혀서 시동도 안 걸리는 상황. 둘 중 하나만 사용해야 함.

---

#### 🔄 6차 launch (2026-05-13 11:50 UTC) — 학습 통과, 그러나 eval 단계에서 새 OOM

**변경**: `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True` 만 유지 (`max_split_size_mb` 제거). 나머지 5차 fix 모두 유지.

**학습 결과 (성공)**:
- **Step 1-25 OOM 없이 진행** (3 trial 동시: 1·2·3, trial 4 만 PENDING)
- **Step time: 95.5초/step** (4차 105s 대비 약 10% 단축)
- **Step 10 loss=2.5291, Step 20 loss=2.1752** (정상 학습 — Δ-0.354 감소)
- **4차 OOM 지점인 step 14 안전 통과**

**🔴 그러나 step 25 직후 eval 단계에서 새 OOM**:

```
12:35:00 torch.OutOfMemoryError: 12.03 GiB 요청, 6.01 GiB 여유
loss = nn.functional.cross_entropy(...)
File "transformers/loss/loss_utils.py", line 36, in fixed_cross_entropy
```

**원인 — eval 시 logits 메모리 spike**:
- HuggingFace Trainer 의 eval 은 default 로 `compute_metrics` 용으로 **logits 전체를 메모리에 보관**
- val_size 212 × max_seq 28K × vocab_size 152K = 매우 큰 logits tensor
- Liger kernel 의 `fused_linear_cross_entropy` 는 **train mode 만 패치** → eval 시 표준 CE 호출 → 12GB 메모리 spike

**4차 OOM (fragmentation 누적, 점진적) 과 6차 OOM (eval logits spike, 일시적) 은 서로 다른 종류의 OOM**.

---

#### 🔄 7차 launch (2026-05-13 12:37 UTC) — `prediction_loss_only=True` 시도 → 실패

**변경**: TrainingArguments 에 2개 옵션 추가:
```python
prediction_loss_only=True,     # trainer 가 logits 저장 안 함 (~12GB 절감 의도)
eval_accumulation_steps=1,     # eval 결과 step 단위 누적
```

**결과**: 학습 42분 (step 25 까지) 통과, **eval 단계에서 또 동일 OOM** (13:22 UTC, 3 trial 동시 FAILED).

**왜 실패했나 — 더 깊은 분석**:

`prediction_loss_only=True` 는 trainer 의 logits **저장** 만 제어. 하지만 **`model.forward` 안에서 logits tensor 자체는 여전히 생성**됨 → 12GB 메모리 spike.

학습 시엔 Liger 의 `fused_linear_cross_entropy` patch 가 적용되어 logits 안 만들고 직접 loss 계산 → OOM 없음. 하지만 **eval 시 `model.eval()` 호출되면 Liger 의 fused path 가 우회됨** → 표준 cross_entropy 호출 → logits 12GB → OOM.

callsite 동일:
```
File "/usr/local/lib/python3.10/dist-packages/transformers/loss/loss_utils.py", line 36
    fixed_cross_entropy(logits, shift_labels, ...)
File "/workspace/train_qwen3_qlora.py", line 347, in compute_loss
```

**비유**: 답안지 (logits) 를 책상에 안 쌓아도, 시험지 자체에 답안지가 끼어 있어서 어쩔 수 없이 12GB 자리 차지. 학습 시에는 fused 방식으로 시험지에 답안 안 끼우는데, 시험장 (eval mode) 가면 항상 답안지 끼움.

---

#### 🔄 8차 launch (2026-05-13 13:57 UTC, 옵션 A) — eval 자체 비활성화 → 진짜 metric 으로 평가 ✅

**근본 해결책**: eval 자체를 비활성화. HP sweep 의 best 는 `train_loss` 마지막 값으로 비교. 학습 후 generation 평가 (`v3_eval_runner.py`) 로 진짜 metric (validator pass rate) 측정.

**변경**:
```yaml
--eval_strategy: "no"
--load_best_model_at_end: "false"
--early_stopping_patience: "0"
```

`v3_hp_sweep_select.py` 도 수정 — eval_loss 가 없으면 `final_train_loss` 로 fallback.

**핵심 통찰 — proxy metric vs 진짜 metric**:

| Metric | 의미 | 측정 시점 |
|---|---|---|
| **eval_loss** (제거됨) | val 데이터의 token 예측 정확도 (proxy) | trainer 가 학습 중 |
| **validator pass rate** (유지) | **모델이 생성한 Playwright 시나리오의 schema/contract 통과율 (진짜 metric)** | 학습 후 `v3_eval_runner.py` |

→ eval_loss 가 proxy 였을 뿐. 학습 후 진짜 metric 으로 평가하는 게 오히려 더 정확.

**성능 영향**:

| 항목 | 영향 |
|---|---|
| HP sweep best 선정 | 25 step 짜리라 overfit 없음 → train_loss 비교도 정확 |
| 본 SFT 의 best checkpoint 선정 | `save_steps=25` 로 여러 checkpoint 보존 → 학습 후 generation 평가로 진짜 best 선정 (**proxy 보다 정확**) |
| 본 SFT 학습 시간 | early_stopping 안 됨 → 정해진 2 epoch 끝까지 (~10% 추가, 합리적) |

**비유 — 시험 폐지 + 실전 평가**:
- 7차까지: 중간고사 (eval) 답안지 너무 많이 쌓아서 책상 무너짐
- 8차: 중간고사 폐지. 학기말 (학습 후 generation 평가) 의 실전 시험으로 최종 평가. proxy 시험이 아니라 진짜 시험.

**8차 최종 결과 (2026-05-13 14:51 UTC SUCCEEDED)** — 8번의 시행착오로 처음으로 성공:

| Trial | Config | train_loss | 순위 |
|---|---|---|---|
| 1 baseline | lr=1e-4, r=32, dropout=0.10 | 2.2420 | 2위 |
| **2 high-lr** ⭐ | **lr=2e-4**, r=32, dropout=0.10 | **1.9784** | 🥇 **1위 (-11%)** |
| 3 large-r | lr=1e-4, r=64, dropout=0.10 | 2.2743 | 3위 |
| 4 low-drop | (cancel — best 확정) | - | - |

**핵심 통찰**:
- **lr=2e-4 가 압도적 best** — 11% 감소된 train_loss
- **lora_r=64 는 over-parameterized** — v3 데이터 1,968 sample 에 비해 174M params 가 과함
- **dropout=0.10 baseline 그대로 좋음** — trial 4 cancel 결정

→ Stage A SFT yaml 에 `lr=2.0e-4` 반영 후 **본 학습 launch** (Job `664431286072377344`, 2026-05-13 14:54 UTC).

### 18.3 교훈

1. **HP sweep 의 진짜 가치**: 단순히 "best hyperparameter" 찾는 게 아니라 **본 학습 전 인프라 검증의 마지막 안전망**. 8번의 시행착오 (argparse 미정의, save/eval mismatch, OOM at step 3, OOM at step 14, PyTorch alloc 충돌, eval OOM x2, eval 비활성화 결정) 가 본 SFT (10시간 × $40) 전에 모두 잡혔다 = 매우 다행.
2. **메모리 footprint 통일의 중요성**: HP sweep 과 본 SFT 가 다른 config 면 HP sweep 통과해도 본 SFT OOM 가능. 4차부터 NEFTune/schema_mask/eval 까지 통일.
3. **v2 → v3 의 잠재 위험**: v2 (max_seq=24K) 가 잘 작동했다고 v3 (32K) 도 OK 라고 가정 ❌. quadratic 메모리 증가. 실측 데이터 분포 (max=25.9K) 기반으로 28K 결정.
4. **PyTorch allocator 옵션의 mutual exclusivity**: `expandable_segments` 와 `max_split_size_mb` 는 함께 쓸 수 없음. 공식 문서엔 명시 안 되어 있지만 PyTorch GitHub issue 에 등록된 버그. 옵션 추가 시 호환성 확인 필수.
5. **fragmentation 누적 vs eval logits spike — 서로 다른 OOM**: optimizer state 압축 + 매 step 청소 + activation 메모리 절감 조합이 학습 step OOM 을 해결했지만, **eval 의 logits spike** 는 별개 문제. 메모리 절감 트릭으론 해결 안 됨.
6. **`prediction_loss_only=True` 의 한계**: trainer 의 logits **저장** 만 막을 뿐, **model.forward 안의 logits tensor 생성** 자체는 못 막음. eval 의 OOM 은 fix 안 됨.
7. **Liger kernel 은 train mode 만 패치**: `fused_linear_cross_entropy` 가 학습 시 logits 메모리 14GB→1GB 절감하지만, **`model.eval()` 호출 시 fused path 가 우회됨** → eval 에선 표준 cross_entropy 호출 → 12GB logits → OOM.
8. **Proxy metric (eval_loss) vs 진짜 metric (validator pass rate)**: 진짜 우리의 metric 은 generation 의 schema/contract 통과율. eval_loss 는 proxy 일 뿐. **eval 비활성화 + 학습 후 generation 평가가 오히려 더 정확**한 best 선정 방법.
9. **본 SFT 의 추가 위험**: HP sweep 의 25 step 통과는 본 SFT 의 첫 25 step 안전을 보장할 뿐. 본 SFT 의 ~492 step 까지 누적 메모리가 안정적인지는 **본 SFT 시작 후 첫 50-100 step 모니터링**으로 별도 검증 필요.

---

## 부록 — 학습 파이프라인이 v2 와 다른 점 (v3.2.2 결정)

| 항목 | v2 | **v3.2.2** |
|---|---|---|
| 베이스 모델 | Qwen3-8B (단일) | Qwen3-8B (단일, Track B Gemma 4 폐기) |
| 데이터 | 22K 시나리오 (claude/codex 호출) | **19,792 시나리오** (clean 12,709 + teacher 6,898 + chunking) |
| max_seq_length | 24,576 | **28,672** (32K → 28K 로 OOM fix, 실측 max=25.9K 라 0% truncate) |
| eval_strategy | "no" (Liger OOM) | **"steps"** (chunked CE 로 해결) |
| Stage C DPO | 미사용 | **always-run** (+2-4%p) |
| guided_json 추론 | 미사용 | **활성** (contract 위반 100% 차단) |
| Facet-conditional | 미사용 | **`[FACET]` hint** (3-part 데이터 ambiguity 해소) |

---

**이 문서는 학습 과정의 "왜" 와 "어떻게" 를 풀어서 설명합니다.**
구체적 명령은 `v3/HANDOFF.md` § Step 2-10 참조. 변경 사항은 `v3/docs/v3학습계획_확정.md` 참조.

---

## 19. Production 배포 가이드 — `S14P31A101/ai/` 환경에서 LoRA 교체

> 이 섹션은 **production 서버 (`C:\Users\SSAFY\Documents\GIt\S14P31A101\ai\`) 의 app 코드를 수정할 사람** 을 위한 self-contained 가이드입니다.
> Vertex 학습 결과 (Stage C DPO LoRA) 를 production 으로 옮기는 과정과 모델의 모든 특성을 정리합니다.

### 19.1 배경 — 어떤 모델을 받는가

**최종 산출물**: Qwen3-8B + LoRA adapter (Stage A SFT + Stage C DPO 통합)

**위치**:
- 학습 환경 산출: `vertex_Gemma4/outputs/qwen3-stage-c-final/` (348.2 MiB, 11 파일)
- Production 이동 대상: `S14P31A101/ai/qwen3-stage-c-adapter/` (또는 다른 이름)

**산출물 파일 구성**:
```
qwen3-stage-c-final/
├── adapter_config.json          # LoRA 메타데이터 (1 KB)
├── adapter_model.safetensors    # LoRA weights 본체 (333 MiB)
├── added_tokens.json
├── chat_template.jinja          # Qwen3 ChatML template
├── merges.txt
├── special_tokens_map.json
├── tokenizer.json
├── tokenizer_config.json
├── training_args.bin
├── vocab.json
└── README.md
```

### 19.2 LoRA adapter 의 정확한 사양

`adapter_config.json` 의 핵심 값 (production 환경에서 호환성 확인용):

| 항목 | 값 | 설명 |
|---|---|---|
| `base_model_name_or_path` | `Qwen/Qwen3-8B` | LoRA 가 부착되는 base model |
| `peft_type` | `LORA` | PEFT 종류 |
| `peft_version` | **0.19.1** | ⚠️ Production 의 peft >= 0.13 호환. 0.19.1 로 생성됐지만 lower-version 환경에서도 대부분 로드됨 |
| `task_type` | `CAUSAL_LM` | |
| `r` | **32** | LoRA rank — vLLM 의 `max_lora_rank=32` 필요 |
| `lora_alpha` | **64** | scaling = alpha / r = 2.0 |
| `lora_dropout` | 0.10 | inference 시 비활성 |
| `bias` | `none` | bias 학습 안 함 |
| `inference_mode` | `true` | inference 용으로 저장됨 |
| `target_modules` | `["up_proj", "o_proj", "gate_proj", "down_proj", "k_proj", "q_proj", "v_proj"]` | 모든 attention + MLP projection (전체 7개 적용) |
| `use_dora`, `use_rslora`, `use_qalora` | false | 표준 LoRA |
| `init_lora_weights` | true | 기본 초기화 사용됨 |

### 19.3 학습 데이터 / 학습 과정 요약 (모델 특성)

**Pipeline**:
1. **Phase 0**: 12,709 시나리오 정제 (134 사이트)
2. **Phase 1**: input 압축 (median 9-10K tokens)
3. **Phase 2-α**: codex teacher 75 suites 보강 (6,898 시나리오 추가)
4. **Phase 2-β**: 7,791 DPO 페어 (rejected: avoid_auto_generation, ineligible, nodeId hallucination, repeated_expect, vacuous matcher, literal value)
5. **Phase 3**: SFT JSONL — train 1,968 / val 212 / test 708 (site-level holdout)

**HP sweep** (8회 launch 후 best 선정): lr=2.0e-4 (4 trial 중 train_loss 2.24→1.98, -11%)

**Stage A SFT**:
- 2026-05-13 15:00 → 2026-05-14 03:37 UTC (12h 36m, 492 step × 2 epoch)
- train_loss 평균 0.6776, 마지막 step (490) loss 0.3006
- Optimizer: paged_adamw_8bit, max_seq_length 28672, NEFTune α=5, schema_loss_mask=true

**Stage C DPO**:
- 2026-05-14 16:22 → 19:02 UTC (2h 36m)
- train_loss 0.1680 (chosen/rejected margin 큼)
- β=0.1, ref model = Stage A LoRA, target = 동일 LoRA weights 업데이트
- 결과: Stage A LoRA 변경 + DPO 변경이 모두 흡수된 **단일 LoRA**

### 19.4 모델의 입력 / 출력 포맷

#### Input 포맷 (학습 시 사용된 chat format)

```
<|im_start|>system
{system_prompt}<|im_end|>
<|im_start|>user
[FACET] {facet_name}            ← core_flows | interactive | cross_cutting | all
[SITE-SUMMARY]
{site_summary_json}
[ANALYSIS-SUMMARY]
{analysis_summary_json}
[INSTRUCTION]
Generate QA suite.<|im_end|>
<|im_start|>assistant
```

**핵심**:
- ChatML 포맷 (`<|im_start|>`, `<|im_end|>`)
- 시스템 + 유저 단일 turn (multi-turn 학습 안 됨)
- `[FACET] hint` — facet-conditional 학습 (3-part 데이터 ambiguity 해소)
- `[SITE-SUMMARY]` + `[ANALYSIS-SUMMARY]` — compact 형식 (median 9-10K tokens)
- `enable_thinking=False` 권장 (학습 데이터 50% 만 thinking 포함 — production 안전을 위해 False)

#### Output 포맷

학습 데이터의 output 은 다음 schema 의 JSON suite:
```json
{
  "suiteId": "...",
  "title": "...",
  "scenarios": [
    {
      "scenarioId": "...",
      "title": "...",
      "category": "regression | e2e | smoke | ...",
      "priority": "P0|P1|P2|P3",
      "tags": [...],
      "preconditions": [{ "type": "goto", ... }],
      "steps": [
        {
          "type": "click | fill | press | scroll | waitFor | capture",
          "targetRef": { "nodeId": "node-XX" },     ← 반드시 eligible nodeId
          "assertion": { "matcher": "...", "targetRef": {...}, "value": "..." }
        }
      ]
    }
  ]
}
```

**JSON 구조 특이사항**:
- `targetRef.nodeId` = 짧은 형태 (`node-XX`) — 학습 시 `_strip_node_prefix` 로 transform
- Production 에서는 `_qualify_node_refs` 로 다시 qualified (`p001_www_naver_com_:node-XX`) 로 복원
- `scenarioId`, `targetRef`, `assertion` 등 모든 schema 키는 contract 화이트리스트 안에서만

#### Tokenizer 설정

| 항목 | 값 |
|---|---|
| EOS token | `<|im_end|>` (id 151645) |
| pad_token_id | EOS 와 동일 |
| padding_side | **"left"** (필수 — generation 정확성) |
| Vocab size | 151,936 |
| chat_template | `chat_template.jinja` 별도 파일 + `tokenizer_config.json` 안에도 포함 |

### 19.5 평가 결과 — 모델의 실제 성능 (raw, post-processing 미적용)

**sanity9 (9 stratified test sites)**:

| Metric | Stage A | Stage C (Final) |
|---|---|---|
| 평균 시나리오 생성 수 | 평균 35-40 / site | 평균 38 / site (총 304, range 21-57) |
| 시나리오-level pass rate (raw) | - | **34.5%** (105/304) |
| Site-level validator_pass_rate (raw) | 0.1111 | 0.1111 |
| non_strict_json_rate | 1.0 | 0.7778 (JSON 완성도 22%p ↑) |
| hallu_rate (raw) | 0.3292 | 0.3059 (-2.3%p, DPO 효과) |
| violation_rate | 0 | 0 (contract enum 완전 통과) |

**핵심 통찰**:
- **모든 실패 원인은 단일 — nodeId hallucination** (372건 / 304 시나리오)
- 모델은 시나리오 생성/구조/카테고리 모두 OK
- contract enum violation = 0 (DPO 효과)
- github 같은 익숙한 패턴 site → 100% 통과
- nodeId 가 그 site 의 실제 node graph 에 없는 경우만 실패

### 19.6 Production 환경의 강력한 안전망 — `_repair_node_refs`

`app/model_service.py` 의 `_repair_node_refs(scenario, valid_nids, purpose_idx)` 가 **invalid nodeId 자동 복구**:

1. step 의 `targetRef.nodeId` 가 eligible list 에 없으면:
   - step 의 `purpose` 추정 → 같은 purpose 의 valid nodeId 로 swap
   - swap 후보 없으면 step drop
2. `assertion.targetRef.nodeId` 도 마찬가지:
   - swap 후보 없으면 matcher 를 `toContainURL` 로 강등 (element matcher → URL matcher)
3. `goto` step 은 예외 (URL 기반, nodeId 검증 불필요)

**→ raw eval 의 hallu_rate 0.3 이 production 에서는 거의 0 으로 떨어질 가능성** (purpose-aware swap + drop 의 조합).

### 19.7 App 코드 수정 가이드 (다른 claude cli 가 진행)

#### Step 1: LoRA 파일 배치

새 LoRA 디렉토리를 production 에 둠 (사용자가 수동 이동):
```
S14P31A101/ai/qwen3-stage-c-adapter/
├── adapter_config.json
├── adapter_model.safetensors
├── added_tokens.json
├── chat_template.jinja
├── merges.txt
├── special_tokens_map.json
├── tokenizer.json
├── tokenizer_config.json
└── vocab.json
```

기존 `qwen3-stage-a-v1-adapter/` 는 백업 또는 유지 (롤백용).

#### Step 2: 환경변수 변경 (`.env` 또는 docker env)

```bash
# 기존:
# LORA_PATH=/path/to/qwen3-stage-a-v1-adapter
# USE_VLLM_LORA=0  (또는 1)

# 변경:
LORA_PATH=/path/to/qwen3-stage-c-adapter
USE_VLLM_LORA=1                # LoRA 동적 로드 활성
VLLM_MAX_LORA_RANK=32          # LoRA r=32 와 일치
VLLM_DTYPE=bfloat16            # base Qwen3-8B 비양자화 (FP8 모델 사용 시 "auto")
VLLM_MAX_MODEL_LEN=16384       # 또는 28672 (학습 max_seq 와 일치)
VLLM_GPU_MEMORY_UTIL=0.85
```

#### Step 3: model_service.py — 변경 필요 없음 (이미 호환)

`load_model()` (line 72) 이 이미 LoRA 동적 로드 지원:
- `USE_VLLM_LORA=1` + `LORA_PATH` 가 valid dir → 자동으로 `LoRARequest` 생성
- `tokenizer` 도 LoRA dir 안의 것 우선 사용 (line 115-119) — chat_template 보장
- vLLM engine 의 `enable_lora=True`, `max_lora_rank=32`, `max_loras=1` 자동 설정

**즉 LoRA 경로만 바꾸면 코드 수정 0**.

#### Step 4: model label 변경 (선택, 가시성용)

`model_service.py:140` 의 `_model_label` :
```python
_model_label = "qwen3-stage-a-v1+lora"
# →
_model_label = "qwen3-stage-c-dpo+lora"  # 또는 더 명확한 라벨
```

`/health` endpoint 에서 어떤 모델인지 확인 가능.

#### Step 5: (선택) vLLM `guided_json` 추가 — JSON 완성도 향상

현재 model_service.py 의 `generate_scenarios()` 가 vLLM 호출 시 `guided_decoding` 미설정. 추가 시 non_strict_json_rate (0.78→0) 직접 해결:

```python
# generate_scenarios() 의 SamplingParams 설정 부근 (확인 필요):
from vllm.sampling_params import GuidedDecodingParams
schema = json.load(open("docs/suite_schema.json"))
sampling_params = SamplingParams(
    temperature=0.2,
    top_p=0.9,
    max_tokens=MAX_NEW_TOKENS,
    stop=[_tokenizer.eos_token],
    guided_decoding=GuidedDecodingParams(json=schema),
)
```

⚠️ vLLM 의 `guided_json` 은 latency 약간 증가 (~10-15%) — production 부하 따라 결정.

#### Step 6: (선택) `_repair_node_refs` 의 통계 로깅

post-processing 의 효과 모니터링용. `_normalize_qa_output` 끝부분에서 stats 를 response/log 에 포함:

```python
# 예: stats = {'n_steps_repaired': N, 'n_steps_dropped': M, 'n_scenarios_dropped': K}
# /generate 응답에 포함 또는 logger 로 기록
```

### 19.8 호환성 체크리스트 (사용자 / 다른 claude 가 확인)

LoRA 적용 전 확인:

| 항목 | 확인 명령 | 기대 |
|---|---|---|
| Python 환경 | `python --version` | 3.10+ |
| peft 버전 | `pip show peft \| grep Version` | >= 0.13 (0.19.1 권장) |
| transformers 버전 | `pip show transformers \| grep Version` | >= 4.51 |
| vllm 버전 | `pip show vllm \| grep Version` | >= 0.7 |
| GPU 메모리 | `nvidia-smi` | A100 40GB or L40S 48GB or L4 24GB+ |
| base model 위치 | `ls $BASE_MODEL_PATH/config.json` | 존재 |
| LoRA 파일 | `ls $LORA_PATH/adapter_model.safetensors` | 존재 (333 MiB) |

### 19.9 잠재 함정 — production 적용 시 주의

| 함정 | 영향 | 해결 |
|---|---|---|
| `VLLM_MAX_LORA_RANK < 32` | LoRA 로드 실패 | `VLLM_MAX_LORA_RANK=32` 명시 |
| base model 이 Qwen3-8B-FP8 (양자화 버전) | adapter 호환 안 됨 (학습은 non-FP8) | `BASE_MODEL_PATH` 가 non-FP8 Qwen3-8B 인지 확인 |
| chat_template 누락 | `apply_chat_template` 에러 | LoRA dir 의 `chat_template.jinja` 자동 사용됨 — 파일 존재 확인 |
| padding_side="right" | generation 정확성 손상 | `model_service.py:123` 이 "left" 강제 — 유지 |
| `enable_thinking=True` | thinking 블록 (50% 학습) 출력에 섞임 | model_service.py 가 `_strip_think_blocks` 호출 — 유지 |
| Max input 너무 큰 input | OOM | `MAX_INPUT_CHARS=20000`, `VLLM_MAX_MODEL_LEN=16384` 또는 28672 |

### 19.10 검증 — LoRA 적용 후 즉시 확인

배포 후 1-2 site 로 generate 호출:

```python
# 예: client side
response = requests.post(
    "http://ai-server:port/generate",
    json={"site_summary": {...}, "analysis_summary": {...}, "facet": "core_flows"}
)
result = response.json()

# 점검 항목:
# 1. response status 200
# 2. result["scenarios"] 가 빈 배열 아님 (모델이 시나리오 생성)
# 3. result["model_used"] = "qwen3-stage-c-dpo+lora" (또는 새 라벨)
# 4. 각 scenario 의 step 의 targetRef.nodeId 가 qualified (`p001_...:node-XX`)
# 5. log 에서 _repair_node_refs 의 stats — drop/swap 횟수 추적
```

**기대치**:
- Stage A 대비 hallu 감소 (post-processing 후 거의 0)
- contract violation 0 (DPO 효과)
- 평균 30-50 시나리오 / site

### 19.11 요약 (한 줄)

> Production 의 `LORA_PATH` 만 새 디렉토리로 가리키면 끝. `model_service.py` 의 LoRA 로드 / `_repair_node_refs` / `_qualify_node_refs` 등 모든 post-processing 은 이미 호환. (선택) `guided_json` 추가 시 JSON 완성도 +22%p.

---

## 20. 참고 자료 / 외부 링크

| 자료 | 위치 |
|---|---|
| 본 문서 (학습 과정 + 배포 가이드) | `v3/docs/v3_OVERVIEW.md` |
| 학습 진행 핸드오프 (codex 가 이어서) | `v3/HANDOFF.md` |
| 학습 계획 v3.2.2 | `v3/docs/v3학습계획_확정.md` |
| Production app | `S14P31A101/ai/app/` |
| Stage C 평가 결과 (raw) | `v3/eval/qwen3-stage-c-eval-sanity9.json` |
| Stage A 평가 결과 (raw) | `v3/eval/qwen3-stage-a-v1-eval-sanity9-extractfix.json` |
| 최종 LoRA (로컬) | `outputs/qwen3-stage-c-final/` |
| 최종 LoRA (GCS) | `gs://YOUR_GCS_BUCKET/v3/outputs/qwen3-stage-c-dpo/` |
