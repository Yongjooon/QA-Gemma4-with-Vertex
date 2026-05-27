# VERTEX_GEMMA4

웹 사이트 분석 결과를 입력으로 받아 Playwright로 실행 가능한 QA 시나리오 suite JSON을 생성하는 모델을 만들기 위한 실험/학습 코드베이스입니다.

이 저장소의 핵심 흐름은 다음과 같습니다.

1. `site-summary.json`, `scenario-brief.json`, `analysis-summary.json` 같은 웹 분석 산출물을 입력으로 받는다.
2. 모델이 QA Execution Contract를 따르는 구조화 JSON을 생성한다.
3. 생성 결과를 validator, nodeId hallucination, step 다양성, contract violation 관점에서 평가한다.
4. 데이터 정제, SFT, DPO, 추론 제약, 후처리, 재튜닝을 반복하면서 모델을 개선한다.

초기에는 `google/gemma-4-E4B-it` 기반 LoRA/QLoRA 파인튜닝으로 시작했고, 이후 production 후보는 `Qwen3-8B` 단일 트랙으로 전환했습니다. 현재 저장소에는 Gemma4 실험, v2 Qwen3 실험, v3 production 학습 파이프라인, 그리고 v3 이후 mode collapse 보정 계획이 함께 들어 있습니다.

## 프로젝트 목표

일반적인 LLM에게 웹 페이지 분석 결과를 주면 그럴듯한 테스트 설명은 만들 수 있지만, 실제 자동화에 필요한 조건은 훨씬 까다롭습니다.

- JSON이 완전히 파싱 가능해야 한다.
- step type, matcher, capture kind, expected signal이 contract whitelist 안에 있어야 한다.
- 페이지 분석 결과에 존재하는 `nodeId`만 사용해야 한다.
- 단순 로딩 확인만 반복하지 않고 click, fill, expect, capture, scroll, multi-page flow를 다양하게 생성해야 한다.
- 한국어 사이트와 글로벌 사이트 모두에서 안정적으로 동작해야 한다.
- 긴 사이트 요약과 긴 출력 JSON을 다룰 수 있어야 한다.

이 프로젝트는 위 조건을 만족하는 QA 시나리오 생성 전용 모델을 만들기 위해 데이터, 학습, 평가, 추론 구조를 단계적으로 개선해 온 기록입니다.

## 모델 개선 히스토리

### 1. Gemma4 기반 1차 파이프라인

초기 목표는 Gemma4 E4B를 Vertex AI에서 LoRA/QLoRA로 파인튜닝해 웹 액션 이해부터 QA suite 생성까지 이어지는 3단계 모델을 만드는 것이었습니다.

주요 구성:

- `train.py`, `dataset.py`, `config.py`: Hugging Face Transformers + PEFT 기반 학습 루프
- `prepare_mind2web_data.py`: Mind2Web 데이터를 학습 가능한 JSONL로 변환
- `vertex_jobs/*.yaml.template`: Vertex AI Custom Job 템플릿
- `scripts/render_yamls.py`: `.env` 값을 바탕으로 실제 Vertex YAML 렌더링
- `inference/`: 브라우저, 로컬 프록시, Vertex 워커를 잇는 비동기 추론 구조

초기 3단계:

| 단계 | 목적 | 데이터 | 핵심 결과 |
|---|---|---:|---|
| Stage 1 | 일반 웹 액션 이해 | Mind2Web 약 917 train / 55 val | 웹 액션 sequence를 JSON으로 생성하도록 사전 적응 |
| Stage 2 | 페이지 분석 결과에서 QA suite 생성 | Gmarket 중심 reference QA | contract 기반 suite 생성 학습 |
| Stage 3 | 범용 QA 시나리오 카탈로그 학습 | `generalSenario.json` 기반 약 1,800 train / 200 val | 도메인 독립 QA archetype 보강 |

이 단계에서 얻은 가장 큰 교훈은 “모델 학습 코드만 고치면 해결되는 문제가 아니고, 입력 데이터 길이와 출력 스키마 설계가 모델 품질과 GPU 메모리를 같이 결정한다”는 점이었습니다.

### 2. Gemma4 OOM 및 구조 문제 해결

Gemma4 E4B로 32K context 학습을 시도하면서 A100 40GB 환경에서 반복적인 OOM이 발생했습니다. 단순히 `max_seq_length`를 낮추는 것으로는 해결되지 않았고, 실제 batch 안의 자연 토큰 길이와 attention/logits 메모리가 병목이었습니다.

적용한 개선:

- LoRA target을 `all-linear`에서 language model attention/MLP 계층으로 제한
- vision/audio tower에 LoRA가 붙어 추론 device map을 깨뜨리는 문제 제거
- SDPA 사용
- Liger fused linear cross entropy 적용 시도
- SwiGLU, chunked CE, gradient checkpointing, KV cache 비활성화 등 메모리 절감
- `site-summary`와 page brief를 compact 형식으로 압축
- full context를 그대로 넣는 대신 QA contract와 auto-eligible candidate 중심으로 입력 재설계

결론:

- Gemma4 E4B의 head dimension/GQA 구조 때문에 일부 fused attention backend를 사용할 수 없었다.
- 32K context 전체를 A100 40GB에서 안정적으로 학습하는 것은 데이터 압축 없이는 비현실적이었다.
- 메모리 최적화보다 데이터 표현 자체를 바꾸는 것이 더 큰 개선이었다.

관련 문서:

- `docs/모델학습을위한10가지시도.md`
- `TIL/2026-04-23.md`
- `TIL/2026-04-24.md`

### 3. v2: Qwen3 기반으로 전환

Gemma4 실험에서 얻은 교훈을 바탕으로 v2에서는 Qwen3 계열로 production 후보를 옮겼습니다.

전환 이유:

- 한국어와 구조화 JSON 생성에서 Qwen3-8B가 더 유리하다고 판단
- Gemma4의 multimodal architecture 관련 LoRA/device map 리스크 제거
- vLLM 기반 추론 및 긴 출력 평가로 이어가기 쉬움

v2에서 개선한 점:

- 더 넓은 사이트/archetype 데이터 수집
- QA contract compact prompt 설계
- Qwen3-8B + QLoRA Stage A SFT
- thinking-aware/mixed 데이터 구성
- validator와 raw output 기반 평가 로그 작성

v2 평가에서 중요한 진단:

- 학습 자체는 정상 수렴했고 raw output은 schema를 상당히 잘 따랐다.
- 하지만 HF Transformers 기반 평가에서는 긴 suite JSON 출력이 `max_new_tokens`와 속도 한계에 걸렸다.
- validator pass rate 0%처럼 보이는 결과가 실제 모델 실패가 아니라 평가/추론 인프라 한계일 수 있음을 확인했다.
- v3에서는 vLLM, guided JSON, 긴 출력 평가를 먼저 설계해야 한다는 결론을 얻었다.

관련 문서:

- `v2/docs/평가로그.md`
- `v2/docs/v3-qwen3-finetuning-plan.md`
- `v2/docs/qwen3추론이식가이드.md`

### 4. v3: production fine-tune 파이프라인

v3는 현재 저장소에서 가장 중요한 production 지향 파이프라인입니다. Gemma4 트랙을 버리고 Qwen3-8B 단일 트랙으로 정리했습니다.

목표:

- 100개 이상 사이트에서 수집한 분석 결과를 바탕으로 일반화 가능한 QA suite 생성 모델 만들기
- validator pass rate, nodeId hallucination, contract violation, 출력 길이, 한국어 사이트 적응력을 동시에 개선

v3 파이프라인:

```text
원본 사이트 분석 데이터
  -> minimal cleansing
  -> compact input 생성
  -> Codex/LLM teacher로 고품질 QA suite 보강
  -> rule-based DPO negative 생성
  -> Stage A SFT
  -> Stage C DPO
  -> Stage D vLLM guided_json 추론
```

주요 데이터 처리:

- v3 원본 데이터: 약 139개 사이트, 14K+ 시나리오 규모
- `avoid_auto_generation`, ineligible target, thin data를 별도 분리
- 입력을 약 16배 압축해 32K context 안에 넣을 수 있게 변환
- teacher batch로 다양성 높은 QA suite 보강
- contract-aware negative 약 7,791 pair를 만들어 DPO에 사용
- SFT split 예시: train 1,968 / val 212 / test 708 rows

학습 개선:

- Qwen3-8B + QLoRA NF4
- max sequence length 32K
- max new tokens 20K
- facet-conditional prompt: `core_flows`, `interactive`, `cross_cutting`
- sample weight 기반 weighted loss
- NEFTune alpha 5
- schema-aware loss mask
- HP sweep로 learning rate와 LoRA 설정 선택
- Vertex AI FLEX_START A100 기반 학습
- preemption 대비 checkpoint/GCS sync 강화

v3 학습 결과 요약:

| 단계 | 상태 | 주요 결과 |
|---|---|---|
| HP sweep | 완료 | Trial 2 선택: lr `2e-4`, LoRA r `32`, dropout `0.10` |
| Stage A SFT | 완료 | train_loss `0.6776`, final adapter 약 348MiB |
| Stage A merge/eval | 완료 | 긴 JSON 추출 문제와 evaluator mismatch를 분리 진단 |
| Stage C DPO | 완료 | train_loss `0.1680`, contract-aware negative로 보정 |
| Stage C eval | 대기 | DPO 이후 실제 개선 폭 측정 필요 |
| Stage D | 대기 | vLLM + guided_json으로 production 추론 안정화 |

관련 문서:

- `v3/README.md`
- `v3/HANDOFF.md`
- `v3/docs/v3학습계획_확정.md`
- `v3/docs/suite_schema.json`

### 5. v3 이후: mode collapse 보정 계획

Stage C 이후 NAVER 출력에서 mode collapse 문제가 관찰되었습니다.

관찰된 실패:

- 60개 시나리오가 거의 모두 `auth_entry` 계열로 쏠림
- step type이 `waitFor` 위주로 붕괴
- click, expect, capture, fill 등이 거의 생성되지 않음
- 참조 nodeId가 2개 정도로 좁아짐
- reasoning 문장이 반복됨

진단한 원인:

- greedy decoding(`temperature=0.0`)이 반복 attractor를 강화
- `_slim_site_summary`에서 `avoid_auto_generation` 패턴을 너무 일찍 제거해 모델이 카테고리 후보를 보지 못함
- teacher data 자체도 `waitFor` 비중이 높아 약점이 증폭됨
- DPO가 “안전하고 단순한 출력”을 선호하도록 작용했을 가능성

보정 계획:

| Phase | 목적 | 조치 |
|---|---|---|
| Phase 1 | 학습 없이 추론 보정 | temperature/top_p/repetition penalty 조정, guided_json 활성화, summary filter 완화 |
| Phase 2 | Stage A vs Stage C 비교 | DPO가 collapse를 악화했는지 진단 |
| Phase 3 | 데이터 보강 + mini SFT | self-generated positive, 수작업 search/capture/multi-page 예제 추가 |
| Phase 4 | 게이트 평가 | step 다양성, nodeId 다양성, category coverage, validator 유지 여부 평가 |
| Phase 5 | 추가 재학습 | 부족한 카테고리 중심으로 1회 더 보강 |

관련 파일:

- `v3_튜닝/PLAN.md`
- `v3_튜닝/PROGRESS.md`
- `v3_튜닝/RUN_GUIDE.md`
- `v3_튜닝/scripts/measure_metrics.py`
- `v3_튜닝/scripts/diagnostic_compare.py`
- `v3_튜닝/scripts/build_sft_dataset.py`

## 현재 추천 사용 경로

새로 이어서 작업한다면 v3를 기준으로 보는 것이 좋습니다.

1. `v3/HANDOFF.md`에서 현재 진행 상태 확인
2. `v3/docs/v3학습계획_확정.md`에서 전체 production 설계 확인
3. `v3/scripts/training/vertex_qwen3_stage_c_dpo.yaml` 및 eval YAML로 Stage C 평가 진행
4. `v3/scripts/v3_stage_d_deploy.py`로 guided JSON 추론 검증
5. mode collapse가 재현되면 `v3_튜닝/RUN_GUIDE.md`의 Phase 1부터 적용

Gemma4 실험은 버려진 것이 아니라, 데이터 압축과 Vertex 학습 인프라를 설계하게 만든 기반 실험입니다. 실제 production 후보는 v3 Qwen3 라인입니다.

## 디렉토리 구조

```text
.
├── train.py / dataset.py / config.py
│   └── Gemma4 LoRA/QLoRA 학습 루프와 공통 데이터셋 코드
├── prepare_mind2web_data.py
│   └── Mind2Web 데이터를 초기 Stage 1 학습용으로 변환
├── submit_vertex_job.py / run_local_smoke.py
│   └── Vertex 제출 및 로컬 smoke test
├── vertex_jobs/
│   └── Gemma4 계열 Vertex Custom Job 템플릿
├── inference/
│   └── 브라우저 UI, 로컬 FastAPI 프록시, Vertex 워커 기반 추론 구조
├── docs/ and TIL/
│   └── Gemma4 실험, OOM 디버깅, Vertex 추론 운영 기록
├── scratch/
│   └── v1/v2 데이터 빌더, reference QA 생성, 실험용 스크립트
├── files/ and data/
│   └── 소규모 학습/검증 JSONL 및 dataset card
├── v2/
│   └── Qwen3 전환 실험, 추가 사이트 분석, v2 평가 로그
├── v3/
│   └── Qwen3-8B production SFT/DPO/eval/deploy 파이프라인
├── v3_튜닝/
│   └── mode collapse 진단 및 보정용 mini tuning 계획/스크립트
└── .env.example
    └── 개인 GCP/Vertex 설정 템플릿
```

## GitHub에 포함하지 않는 것

이 저장소는 코드, 문서, 템플릿 중심으로 관리합니다. 다음 항목은 크기가 크거나 재생성 가능하거나 민감정보를 포함할 수 있어 Git에서 제외합니다.

- `.env`, 인증 키, service account JSON, token류
- `outputs/`, `checkpoints/`, 모델 weight(`*.safetensors`, `*.bin`, `*.pt`, `*.ckpt`)
- `v2/data/`
- `v3/data*`, `v3/data_teacher*`
- `qa 분석/`
- `scratch/qa-sft-*.jsonl`
- 로그와 임시 파일

대용량 모델 산출물과 학습 데이터는 GCS 또는 별도 artifact 저장소에 두는 전제입니다.

## 기본 세팅

```bash
cp .env.example .env
python scripts/render_yamls.py
pip install -r requirements.txt
```

추론 프록시를 로컬에서 사용할 때:

```bash
pip install -r inference/requirements.txt
python inference/proxy.py
```

Vertex/GCS를 사용하려면 별도로 Google Cloud 인증과 프로젝트 설정이 필요합니다.

```bash
gcloud auth login
gcloud config set project <your-project-id>
```

## 주요 실행 흐름

### Gemma4 실험 재현

Gemma4 라인은 top-level script와 `vertex_jobs/`를 기준으로 실행합니다.

```bash
python prepare_mind2web_data.py
python scratch/build_stage1_jsonl.py
python scripts/render_yamls.py
gcloud ai custom-jobs create --region=us-central1 --config=vertex_jobs/vertex_stage1_job.yaml
```

다만 production 기준으로는 v3 Qwen3 파이프라인을 우선 사용하세요.

### v3 Qwen3 production 파이프라인

```powershell
# 데이터 정제 및 compact input
python v3/scripts/v3_cleanse_min.py
python v3/scripts/v3_compact_inputs.py

# DPO negative 생성 및 teacher prompt 준비
python v3/scripts/v3_synthesize_dpo_negatives.py
python v3/scripts/v3_call_teacher.py prepare-prompts

# teacher batch 이후 SFT/DPO 데이터 정리
.\v3\scripts\run_post_codex.ps1

# HP sweep 및 Stage A 학습
python v3/scripts/v3_hp_sweep_launch.py
python v3/scripts/v3_hp_sweep_select.py
gcloud ai custom-jobs create --region=us-central1 --config=v3/scripts/training/vertex_qwen3_stage_a.yaml

# Stage C DPO
gcloud ai custom-jobs create --region=us-central1 --config=v3/scripts/training/vertex_qwen3_stage_c_dpo.yaml
```

Stage D 배포와 guided JSON 추론은 다음 스크립트를 기준으로 합니다.

```powershell
python v3/scripts/v3_stage_d_deploy.py `
  --stage-a-adapter gs://<bucket>/v3/outputs/qwen3-stage-a-v1 `
  --stage-c-adapter gs://<bucket>/v3/outputs/qwen3-stage-c-dpo
```

## 평가 기준

모델 개선 여부는 단순 train loss가 아니라 생성 결과의 실행 가능성으로 판단합니다.

| 지표 | 의미 |
|---|---|
| validator pass rate | QA suite가 contract와 schema를 통과하는 비율 |
| contract violation rate | whitelist 밖 step/matcher/signal 사용률 |
| nodeId hallucination rate | 입력 분석 결과에 없는 nodeId를 참조한 비율 |
| parse fail rate | JSON 파싱 실패율 |
| truncation rate | 긴 출력이 잘려 suite가 완성되지 않은 비율 |
| step type diversity | waitFor만 반복하지 않고 click/fill/expect/capture 등이 섞이는 정도 |
| category coverage | auth/search/navigation/content/capture 등 시나리오 범주 다양성 |
| multi-page coverage | 여러 페이지를 엮는 flow 생성 여부 |

v3의 목표는 Stage D에서 validator pass rate 92% 이상, contract violation 1% 이하, nodeId hallucination 3% 이하입니다.

## 참고 문서

- `v3/README.md`: v3 production 파이프라인 상세
- `v3/HANDOFF.md`: 2026-05-14 기준 학습 진행 상태와 다음 액션
- `v3/docs/v3학습계획_확정.md`: v3 설계 원문
- `v2/docs/평가로그.md`: Qwen3 v2 평가와 v3로 넘어간 이유
- `docs/모델학습을위한10가지시도.md`: Gemma4 OOM과 데이터 재설계 기록
- `docs/vertex환경에서의추론.md`: Vertex 기반 추론 운영 구조
- `v3_튜닝/PLAN.md`: mode collapse 보정 계획

## 한 줄 요약

이 저장소는 “웹 분석 JSON -> 실행 가능한 Playwright QA suite JSON”을 생성하는 모델을 만들기 위해, Gemma4 LoRA 실험에서 시작해 Qwen3-8B SFT/DPO/vLLM guided JSON production 파이프라인으로 발전시킨 전체 기록입니다.
