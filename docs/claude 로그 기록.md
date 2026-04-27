# Claude 작업 로그 — Gemma4 파인튜닝 (2026-04-22)

## 세션 개요

- **목표**: Mind2Web 1차 학습 완료된 Gemma4 모델에 QA 시나리오 생성 데이터로 2차 파인튜닝 수행
- **환경**: Vertex AI Custom Training (A100 40GB, FLEX_START), GCS, Artifact Registry
- **프로젝트**: `<YOUR_PROJECT_ID>`

---

## 1. 현황 파악 (세션 시작)

### 로컬 워크스페이스 구조 확인

```
vertex_Gemma4/
├── train.py, dataset.py, prompt_builder.py, config.py
├── Dockerfile, requirements.txt
├── submit_vertex_job.py
├── prepare_mind2web_data.py
├── vertex_mind2web_job.yaml
├── data/                    # 전처리된 Mind2Web 로컬 데이터
├── outputs/                 # 로컬 smoke 결과
└── TIL/2026-04-21.md
```

### Vertex AI 및 GCS 상태 확인

| 항목 | 상태 |
|---|---|
| 1차 학습 Job | `JOB_STATE_SUCCEEDED` (gemma4-mind2web-stage1-flex-20260422) |
| GCS 버킷 | `gs://<YOUR_BUCKET>/` |
| 1차 adapter | `gs://.../outputs/gemma4-mind2web-stage1/` 저장 완료 |
| 1차 checkpoint | `checkpoint-50`, `checkpoint-100`, `checkpoint-120` 보존 |

---

## 2. 2차 학습 데이터 준비

### files/ 폴더 데이터 확인

| 파일 | 예제 수 | 용도 |
|---|---|---|
| `qa-sft-train.jsonl` | 20개 | 학습용 |
| `qa-sft-val.jsonl` | 6개 | 검증용 |
| `qa-sft-train.with-meta.jsonl` | 20개 | 디버그용 |
| `qa-sft-val.with-meta.jsonl` | 6개 | 디버그용 |
| `build-qa-sft-data.py` | — | 재현 스크립트 |
| `qa-sft-dataset-card.md` | — | 데이터셋 스펙 문서 |

### 데이터 포맷

```json
{
  "messages": [
    {"role": "user",      "content": "QA 자동화 전문가... [final-report JSON]"},
    {"role": "assistant", "content": "{QA-senario JSON}"}
  ]
}
```

- 기존 train.py는 `input_text/output_text` 또는 `instruction/output` 포맷만 지원
- 신규 데이터는 HuggingFace `messages` 포맷 → **코드 수정 필요**

### 토큰 길이 분포 (추정)

- single_scenario 예제 (12개): ~10,000~14,000 tokens
- full_suite/subset 예제 (8개): ~20,000~38,000 tokens

### GCS 업로드

```
gs://.../qa-stage2/train.jsonl  ← 업로드 완료
gs://.../qa-stage2/valid.jsonl  ← 업로드 완료
```

---

## 3. 코드 수정

### dataset.py — messages 포맷 지원 추가

**추가된 함수/클래스:**

```python
def detect_jsonl_format(path) -> str:
    # 첫 줄을 읽어 'messages' 키 존재 여부로 포맷 판별
    # return 'messages' or 'text'

class MessagesCausalLMDataset(Dataset):
    # HuggingFace messages 포맷 처리
    # tokenizer.apply_chat_template() 사용 → Gemma-it 정확한 turn marker 적용
    # 사용자 prefix는 label=-100으로 마스킹, assistant 응답만 학습
```

### train.py — 포맷 자동 감지 + initial_adapter_path 추가

**변경 1: 포맷 자동 감지**
```python
data_format = detect_jsonl_format(train_file)
if data_format == "messages":
    train_dataset = MessagesCausalLMDataset(...)
else:
    train_dataset = JsonlCausalLMDataset(...)
```

**변경 2: `--initial_adapter_path` CLI 옵션 추가**
```python
# Stage 1 LoRA 가중치만 로드 (Trainer state는 새로 시작)
# resume_from_checkpoint와의 차이: epoch/step 카운터를 이어받지 않음
def load_initial_adapter(peft_model, adapter_path, local_output_dir):
    # GCS 경로면 로컬로 다운로드 후 safetensors 로드
    # set_peft_model_state_dict()로 가중치 주입
```

---

## 4. Docker 이미지 변경 이력

### 변경 1: gcc 추가 (bitsandbytes triton 컴파일 오류 해결)

```dockerfile
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential gcc g++ \
    && rm -rf /var/lib/apt/lists/*
```

**원인**: `bitsandbytes 0.49.2`가 triton을 통해 CUDA 유틸을 C로 컴파일하는데, 기존 pytorch base 이미지에 gcc가 없었음. 1차 학습 시점에는 pip이 triton 미사용 버전(0.43.x)을 설치했고, 2차 빌드 시점에 최신 버전(0.49.2)으로 바뀐 것.

---

## 5. Vertex AI Job 제출 및 오류 해결 이력

### 시도 1 — bitsandbytes import 실패

```
ModuleNotFoundError: Could not import module 'validate_bnb_backend_availability'
RuntimeError: Failed to find C compiler. Please specify via CC environment variable.
```

**조치**: Dockerfile에 `build-essential gcc g++` 추가 후 재빌드/재push

---

### 시도 2 — resume_from_checkpoint로 0초 종료

```
train_runtime: 0.0194s, train_loss: 0, epoch: 1
Warning: logging_steps: 2 (from args) != 5 (from trainer_state.json)
```

**원인**: Stage 1 `checkpoint-120`의 `trainer_state.json`에 `epoch=1.0`이 저장되어 있어, Stage 2 Trainer가 "이미 1 epoch 학습 완료"로 판단하고 즉시 종료.

**조치**: 
- `resume_from_checkpoint: false` 로 변경
- `--initial_adapter_path` 옵션으로 LoRA 가중치만 로드 (Trainer state 제외)

---

### 시도 3 — CUDA OOM

```
torch.OutOfMemoryError: CUDA out of memory. Tried to allocate 8.00 GiB.
GPU 0: 39.39 GiB total, 29.07 GiB allocated, 4.34 GiB free
```

**원인**: `max_seq_length=8192`로 8B 모델(QLoRA 4bit) 실행 시 activation 메모리 초과.

**조치**:
- `max_seq_length`: 8192 → 4096
- `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True` env 추가

---

### 시도 4 — 성공 ✅

**Job**: `gemma4-qa-stage2-20260422-1505`  
**Job ID**: `5435187087663955968`  
**상태**: `JOB_STATE_SUCCEEDED`

---

## 6. 2차 학습 결과

### 학습 로그 (실시간 loss)

| epoch | loss | grad_norm | learning_rate |
|---|---|---|---|
| 0.4 | 4.316 | 3.417 | 9.333e-05 |
| 0.8 | 0.903 | 108.7 | 8e-05 |
| 1.2 | 0.042 | 0.1986 | 6.667e-05 |
| 1.6 | 0.014 | 0.2592 | 5.333e-05 |
| 2.0 | 0.0017 | 0.1093 | 4e-05 |

### 학습 설정

| 파라미터 | 값 |
|---|---|
| 모델 | google/gemma-4-E4B-it (8B) |
| 학습 방식 | QLoRA 4bit |
| LoRA r / alpha | 16 / 32 |
| max_seq_length | 4096 |
| per_device_train_batch_size | 1 |
| gradient_accumulation_steps | 4 |
| num_train_epochs | 3 |
| learning_rate | 1e-4 |
| optimizer | paged_adamw_8bit |
| initial_adapter | stage1/checkpoint-120 |

### GCS 저장 위치

```
gs://<YOUR_BUCKET>/outputs/gemma4-qa-stage2/
├── adapter_model.safetensors    ← 최종 adapter (192.8 MB)
├── adapter_config.json
├── tokenizer.json / tokenizer_config.json
├── chat_template.jinja
├── training_args.bin
├── checkpoint-10/               ← epoch 2 checkpoint
└── checkpoint-15/               ← epoch 3 최종 checkpoint
```

---

## 7. 로컬 다운로드 완료

```
vertex_Gemma4/outputs/gemma4-qa-stage2/
├── adapter_model.safetensors    (192.8 MB)
├── adapter_config.json
├── tokenizer.json               (30.7 MB)
├── tokenizer_config.json
├── chat_template.jinja
├── training_args.bin
└── checkpoint-15/
    ├── adapter_model.safetensors
    ├── adapter_config.json
    ├── trainer_state.json
    ├── training_args.bin
    ├── tokenizer.json / tokenizer_config.json
    ├── chat_template.jinja
    ├── scheduler.pt
    └── rng_state.pth
```

---

## 8. 모델 사용 방법

### 기본 inference

```python
from transformers import AutoTokenizer, AutoModelForCausalLM
from peft import PeftModel
import torch

base_model = AutoModelForCausalLM.from_pretrained(
    "google/gemma-4-E4B-it",
    torch_dtype=torch.bfloat16,
    device_map="auto",
)
model = PeftModel.from_pretrained(base_model, "./outputs/gemma4-qa-stage2")
tokenizer = AutoTokenizer.from_pretrained("./outputs/gemma4-qa-stage2")

messages = [{"role": "user", "content": "QA 자동화 전문가입니다...\n[final-report]\n{...}"}]
inputs = tokenizer.apply_chat_template(messages, return_tensors="pt", add_generation_prompt=True)
outputs = model.generate(inputs, max_new_tokens=4096)
print(tokenizer.decode(outputs[0], skip_special_tokens=True))
```

### 3차 이어학습 시

```yaml
# vertex_qa_stage3_job.yaml 예시
--initial_adapter_path
gs://.../outputs/gemma4-qa-stage2/checkpoint-15
--resume_from_checkpoint
false
```

---

## 9. 주의 사항 및 다음 단계

### 현재 모델의 한계
- train loss가 0.0017까지 수렴 → 20개 예제에 대한 **overfitting 가능성**
- 실제 generalization 성능은 unseen final-report로 검증 필요

### 권장 평가 방법
1. `POST /qa/validate` API로 JSON schema 준수율 측정
2. 새로운 final-report 입력 → QA-senario 생성 → 구조 검증
3. scenarioId, matcher, targetRef 등 필수 필드 누락률 확인

### 데이터 개선 시 재학습
- 데이터를 50~100개로 늘리면 overfitting 완화
- epoch 2.0 근처에서 조기 종료 고려 (loss 0.042 수준)
- 커리큘럼 학습: single_scenario 먼저 2 epoch → 전체 데이터 2 epoch

---

## 10. 전체 GCS 구조 최종 정리

```
gs://<YOUR_BUCKET>/
├── mind2web/
│   ├── train.jsonl              # 957개 Mind2Web 전처리 데이터
│   └── valid.jsonl              # 52개
├── qa-stage2/
│   ├── train.jsonl              # 20개 QA 시나리오 데이터
│   └── valid.jsonl              # 6개
└── outputs/
    ├── gemma4-mind2web-stage1/  # 1차 학습 결과
    │   ├── adapter_model.safetensors
    │   ├── checkpoint-50/
    │   ├── checkpoint-100/
    │   └── checkpoint-120/      ← 2차 학습 initial adapter로 사용
    └── gemma4-qa-stage2/        # 2차 학습 결과
        ├── adapter_model.safetensors
        ├── checkpoint-10/
        └── checkpoint-15/       ← 최종 checkpoint
```
