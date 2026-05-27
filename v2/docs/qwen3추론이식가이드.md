# Qwen3 Stage A 모델 — 추론 환경 이식 가이드 (Gemma4 → Qwen3 마이그레이션)

> **목적**: 기존 Gemma4 용 추론 코드 (proxy.py / worker.py / server.py) 를 Qwen3 학습 모델로 동작하도록 수정하기 위한 완전 핸드오프 문서.
> **대상 독자**: 다른 VSCode 에서 추론 코드를 수정할 Claude.
> **작성일**: 2026-05-05.

---

## 1. 모델 정체성 (변경 사항)

### 1.1 학습된 모델
- **Base**: `Qwen/Qwen3-8B` (non-FP8, bfloat16, ~16GB).
  - **NOT** `Qwen/Qwen3-8B-FP8` — FP8 prequantized 모델 위에 QLoRA NF4 추가 양자화는 transformers 가 명시 차단 (`merge_quantization_configs` 단계 ValueError). v2 학습 시 이 issue 로 base 정정.
- **LoRA Stage A**: r=32, alpha=64, dropout=0.05, target=`q_proj,k_proj,v_proj,o_proj,gate_proj,up_proj,down_proj` (Qwen3 의 모든 attention/MLP linear).
- **학습 결과 (요약)**:
  - 학습 시간 15h 34min on Vertex A100 40GB FLEX_START.
  - train_loss: 2.58 (warmup 시작) → **0.018 (최종, epoch 3.0)** — smooth convergence, 발산 없음.
  - 그러나 train_loss 만 보면 overfitting 의심 가능성 (eval_loss 비활성화로 모니터 못 함). 추론 결과로 진짜 quality 판단.

### 1.2 산출물 위치 (로컬 + GCS)

```
[로컬]
outputs/qwen3-stage-a-v1-adapter/      ← LoRA only (348 MiB)
  ├ adapter_config.json                  (peft 설정)
  ├ adapter_model.safetensors            (LoRA 가중치)
  ├ chat_template.jinja                  (Qwen3 ChatML 템플릿)
  ├ tokenizer.json + tokenizer_config.json + special_tokens_map.json + ...
  └ training_args.bin

outputs/qwen3-stage-a-v1/merged_model/  ← Merged full model (16 GB, bf16)
  ├ config.json
  ├ model-{00001..00004}-of-00004.safetensors   (4 shards)
  ├ model.safetensors.index.json
  ├ generation_config.json
  ├ chat_template.jinja
  └ tokenizer.* (위와 동일)

[GCS — 백업]
gs://YOUR_GCS_BUCKET/outputs/qwen3-stage-a-v1/         ← adapter
gs://YOUR_GCS_BUCKET/outputs/qwen3-stage-a-v1-merged/  ← merged
```

**둘 중 무엇을 쓸지**:
- **merged_model 권장 (운영)**: 단일 모델 로드, 추론 빠름 (peft attach 오버헤드 없음).
- **adapter (반복 실험)**: vLLM `--enable-lora` 로 base + LoRA hot-swap 가능. 다양한 LoRA 비교용.

---

## 2. Gemma4 대비 본질적 차이 (코드 수정 핵심)

### 2.1 Chat Template — Qwen3 는 **ChatML** (Gemma 와 다름)

Gemma 의 `<start_of_turn>user ... <end_of_turn>` 와 다르게, Qwen3 는 OpenAI 와 같은 ChatML:
```
<|im_start|>system
{system message}<|im_end|>
<|im_start|>user
{user message}<|im_end|>
<|im_start|>assistant
<think>
{reasoning}
</think>
{actual JSON output}<|im_end|>
```

`tokenizer.apply_chat_template(messages, ...)` 에 의존하면 자동 처리. **수동으로 만들지 말 것**.

### 2.2 thinking mode — Qwen3 의 핵심 신기능

**학습 데이터 패턴**:
- 50% 학습 예제: `enable_thinking=True` → 모델이 `<think>...</think>` 블록 출력 후 suite JSON
- 50% 학습 예제: `enable_thinking=False` → 모델이 즉시 suite JSON (thinking block 없음)

**추론 시 정책 (사용자 결정)**:
- **`enable_thinking=False` 사용 (권장 — production)**: latency 우선. thinking 없이 즉시 JSON 만 출력.
- `enable_thinking=True`: 품질 우선이지만 출력 토큰 2-3배 증가, latency ↑.

**vLLM 에서 지정**:
```python
# OpenAI client 호출 시
client.chat.completions.create(
    model="qa_lora",
    messages=[...],
    extra_body={
        "chat_template_kwargs": {"enable_thinking": False}
    },
)
```
- vLLM ≥ 0.6.4 부터 `chat_template_kwargs` 지원. 그 이전 버전은 동작 X.

**HF Transformers 에서 지정**:
```python
prompt = tokenizer.apply_chat_template(
    messages,
    tokenize=False,
    add_generation_prompt=True,
    enable_thinking=False,   # ← 여기
)
```

### 2.3 출력 후처리 — `<think>` 블록 제거 필요

`enable_thinking=False` 라도 **모델이 가끔 `<think>...</think>` 출력하는 경우 있음** (학습 데이터에 thinking on 예제가 50% 있어서). 안전하게:

```python
import re
THINK_RE = re.compile(r"<think>.*?</think>", re.DOTALL)

def extract_json_from_output(text: str) -> str:
    s = THINK_RE.sub("", text).strip()
    # markdown 코드 펜스 (있을 수 있음)
    if s.startswith("```"):
        s = re.sub(r"^```(?:json)?\s*\n?", "", s)
        s = re.sub(r"\n?```\s*$", "", s)
    return s.strip()
```

### 2.4 vocab 크기 — Qwen3 = 151,936 (Gemma 와 다름)

logits 텐서가 [batch, seq, **151936**]. 큰 vocab → 메모리 위험 큼. v2 학습 시 OOM 원인 1순위. 추론에서도 max_new_tokens 클수록 메모리 부담.

### 2.5 EOS/Pad token

- Qwen3 EOS = `<|im_end|>` (token id 151645)
- pad_token = EOS (수동 설정 필요): `tokenizer.pad_token = tokenizer.eos_token`
- HF generate 시 `eos_token_id=tokenizer.eos_token_id` 명시 (배치 안 sample 일찍 종료)

---

## 3. 추론 인프라 — vLLM (권장) 설정 정확히

### 3.1 L40S 48GB 환경 가정

L40S 는 CUDA 12.4+ driver 보통 깔려있음 (AWS 의 g5/g6 인스턴스). 이 경우 **vLLM 최신 버전 (0.8.x+) 그대로 사용 가능**.

**확인 방법**:
```bash
nvidia-smi | grep "CUDA Version"  # 12.4 이상이면 vLLM 0.8+ OK
```

### 3.2 vLLM serve 명령 (권장)

**A. Merged model 직접 (운영용, 가장 빠름)**:
```bash
vllm serve outputs/qwen3-stage-a-v1/merged_model/ \
  --max-model-len 32768 \
  --quantization fp8 \              # L40S 의 FP8 native 지원 활용 (메모리 ↓ + 속도 ↑)
  --dtype bfloat16 \
  --gpu-memory-utilization 0.92 \
  --max-num-seqs 16 \
  --enforce-eager false \           # cuda graph compile 활용 (warmup 후 빠름)
  --port 8000
```

**B. Base + LoRA attach (반복 실험용)**:
```bash
vllm serve Qwen/Qwen3-8B \                            # base 모델 (HF Hub 자동 다운)
  --enable-lora \
  --lora-modules qa_lora=outputs/qwen3-stage-a-v1-adapter/ \
  --max-lora-rank 32 \
  --max-model-len 32768 \
  --quantization fp8 \
  --dtype bfloat16 \
  --gpu-memory-utilization 0.92 \
  --max-num-seqs 16 \
  --port 8000
```

옵션 (B) 의 경우 client 호출 시 `model="qa_lora"` 사용.

### 3.3 vLLM 메모리 추정 (L40S 48GB)

- merged_model bf16 weights: 16GB → vLLM dynamic FP8 quant 후 ~9GB
- KV cache (32K context, 16 concurrent seqs, FP8 KV): ~22GB
- 활성값/안전 마진: ~17GB
- **합계: 48GB 안에서 동시 16 요청 처리 가능**

L4 24GB 면? `--max-model-len 16384 --max-num-seqs 4` + `--quantization fp8` 로 가능. 처리량 1/4 수준.

### 3.4 vLLM client 호출 패턴

```python
from openai import OpenAI
client = OpenAI(base_url="http://localhost:8000/v1", api_key="dummy")

resp = client.chat.completions.create(
    model="qa_lora",   # base+LoRA 시. merged 직접 serve 시는 모델 디렉토리명 또는 별칭
    messages=[
        {"role": "system", "content": SYSTEM_TEXT},
        {"role": "user",   "content": USER_TEXT},
    ],
    temperature=0.7,
    top_p=0.8,
    max_tokens=4000,             # enable_thinking=False 면 ~2-3K 면 충분. 여유 있게 4K
    extra_body={
        "chat_template_kwargs": {"enable_thinking": False},   # 핵심!
        # 옵션: vLLM guided decoding 으로 contract 화이트리스트 강제
        # "guided_json": SUITE_JSON_SCHEMA,
    },
)
text = resp.choices[0].message.content
suite_text = extract_json_from_output(text)
suite = json.loads(suite_text)
```

### 3.5 vLLM 이 안 될 때 (CUDA 12.1-12.2 환경 — Vertex 의 A100 등)

**증상**: `RuntimeError: The NVIDIA driver on your system is too old (found version 12020)`.

**해결**:
1. vLLM 0.6.6 (cu121 호환) — 그러나 Qwen3 native support 불확실 (Qwen2 family 로 register 시도)
2. vLLM 0.8.x cu121 wheel 직접 빌드 (소스 빌드, ~30분)
3. **HF Transformers 로 폴백** (다음 §4)

L40S/H100 환경이면 이 issue 없음. 그대로 vLLM 0.8+ 사용 가능.

---

## 4. HF Transformers 폴백 (vLLM 안 될 때)

vLLM 호환성 문제 시 사용. 더 느리지만 안정적.

### 4.1 model load (merged 사용 — peft 불필요)

```python
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

MODEL_DIR = "outputs/qwen3-stage-a-v1/merged_model"

tokenizer = AutoTokenizer.from_pretrained(MODEL_DIR)
if tokenizer.pad_token is None:
    tokenizer.pad_token = tokenizer.eos_token
tokenizer.padding_side = "left"   # generation 시 left padding 필요!

model = AutoModelForCausalLM.from_pretrained(
    MODEL_DIR,
    torch_dtype=torch.bfloat16,
    device_map="auto",
    attn_implementation="flash_attention_2",   # 또는 "sdpa" (flash-attn 없으면)
    low_cpu_mem_usage=True,
)
model.eval()
```

### 4.2 model load (base + LoRA — peft 사용)

```python
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from peft import PeftModel

base_model = AutoModelForCausalLM.from_pretrained(
    "Qwen/Qwen3-8B",
    torch_dtype=torch.bfloat16,
    device_map="auto",
    attn_implementation="flash_attention_2",
)
peft_model = PeftModel.from_pretrained(base_model, "outputs/qwen3-stage-a-v1-adapter/")
peft_model.eval()
tokenizer = AutoTokenizer.from_pretrained("Qwen/Qwen3-8B")
```

### 4.3 inference 호출

```python
messages = [
    {"role": "system", "content": SYSTEM_TEXT},
    {"role": "user",   "content": USER_TEXT},
]
prompt = tokenizer.apply_chat_template(
    messages,
    tokenize=False,
    add_generation_prompt=True,
    enable_thinking=False,   # ← Qwen3 추론 시 핵심 plug
)
inputs = tokenizer(prompt, return_tensors="pt").to(model.device)

with torch.no_grad():
    out = model.generate(
        **inputs,
        max_new_tokens=4096,        # enable_thinking=False 면 4K 충분, True 면 8K 필요
        do_sample=True,
        temperature=0.7,
        top_p=0.8,
        pad_token_id=tokenizer.pad_token_id,
        eos_token_id=tokenizer.eos_token_id,    # 명시 (batch 안 sample 일찍 종료)
    )

# 입력 prompt 길이만큼 잘라서 generation 부분만 디코드
gen_only = out[:, inputs["input_ids"].shape[1]:]
raw_text = tokenizer.batch_decode(gen_only, skip_special_tokens=True)[0]

# <think> 블록 제거 + JSON 파싱
clean_text = extract_json_from_output(raw_text)
suite = json.loads(clean_text)
```

### 4.4 HF Transformers 는 vLLM 보다 5-10배 느림

- vLLM: ~5-10 examples/s on A100, ~10-15 examples/s on L40S
- HF: ~0.2-0.5 examples/s 단일 batch (per-example ~2-4초)

운영에는 vLLM, 디버깅/단위 테스트에만 HF 사용 권장.

---

## 5. 학습 시 사용한 입력 압축/포맷 — **추론 시 정확히 같게** 사용해야 함

학습 데이터의 user message format:
```
[CONTRACT]
{contract_text}        ← 12 step types, 13 matchers, 7 cluster types 정의

[POLICY]
{augmentation_policy_json}    ← {"mix":"balanced","priority_focus":"full_coverage",...}

[SITE-SUMMARY]
{site_summary_compact_json}   ← v2_compact_inputs.py 로 압축

[ANALYSIS-SUMMARY]
{analysis_summary_compact_json}  ← v2_compact_inputs.py 로 압축

[INSTRUCTION]
위 사이트의 site-summary 와 analysis-summary 를 바탕으로 contract 화이트리스트만 사용하는 QA 시나리오 스위트 JSON을 생성하라.
```

**중요**:
- 학습 시 `v2/scripts/v2_compact_inputs.py` 로 입력 압축 (mojibake 정제 + 화이트리스트 필터링) 사용
- 추론 시도 **동일 압축 모듈** 사용해야 학습 데이터 분포와 일치 → 모델이 정상 동작
- v2 의 `compact_site_summary()`, `compact_analysis_summary(max_chars=80000)`, `format_policy_section(aug)` 함수 그대로 import

**추론 게이트웨이 코드 패턴**:
```python
import sys
sys.path.insert(0, "/path/to/vertex_Gemma4/v2/scripts")
from v2_compact_inputs import (
    compact_site_summary, compact_analysis_summary,
    format_policy_section, normalize_augmentation,
    DEFAULT_AUGMENTATION,
)

# raw 입력 받음
site_summary_raw = json.loads(...)        # services/{site}/site-summary.json 원본
analysis_summary_raw = json.loads(...)    # services/{site}/analysis-summary.json 원본
augmentation = augmentation_dict or DEFAULT_AUGMENTATION

# 학습과 동일 압축
site_compact = compact_site_summary(site_summary_raw)
analysis_compact = compact_analysis_summary(analysis_summary_raw, max_chars=80000)
policy_text = format_policy_section(normalize_augmentation(augmentation))

# user message 빌드
user_text = (
    "[CONTRACT]\n" + contract_text +
    "\n\n[POLICY]\n" + policy_text +
    "\n\n[SITE-SUMMARY]\n" + json.dumps(site_compact, ensure_ascii=False) +
    "\n\n[ANALYSIS-SUMMARY]\n" + json.dumps(analysis_compact, ensure_ascii=False) +
    "\n\n[INSTRUCTION]\n위 사이트의 site-summary 와 analysis-summary 를 바탕으로 contract 화이트리스트만 사용하는 QA 시나리오 스위트 JSON을 생성하라."
)
```

`SYSTEM_TEXT` 도 학습 시 그대로:
```
"You are a web QA scenario generator that strictly follows the QA execution contract. Output ONLY a single valid JSON object — no markdown fences, no extra text."
```

---

## 6. 출력 검증 — 학습된 normalize_qa_output 재사용

기존 worker.py 의 `normalize_qa_output(result, brief=brief)` 함수는 **그대로 사용 가능**. 모델 출력의 contract 위반 (matcher/signal 자리 바뀜, nodeId 형식 등) 을 자동 보정.

다만 학습이 잘 되어서 normalize 함수가 보정해야 할 케이스가 v2 보다 줄어들 수 있음. 어쨌든 안전망으로 유지.

---

## 7. 3 파일 수정 핵심 — 변경 포인트 표

### 7.1 `worker.py` 수정

| # | 변경 | 기존 (Gemma) | 새로 (Qwen3) |
|---|---|---|---|
| 1 | `MODEL_PFX` (env) | `outputs/gemma4-stage3-v1/merged_model/` | `outputs/qwen3-stage-a-v1-merged/` (or `-v1/merged_model/`) |
| 2 | `download_model()` 내 GCS prefix | gemma4-stage3-v1 | qwen3-stage-a-v1-merged |
| 3 | `load_model()` 내 4-bit 폴백 분기 (VRAM<35GB) | 기존 | Qwen3 도 동일하게 4-bit 가능. 하지만 **A100 40GB 면 bf16 그대로** 권장. |
| 4 | tokenizer 로드 후 추가 | 없음 | `tokenizer.padding_side = "left"` (Gemma 도 어차피 권장이지만 Qwen3 는 필수) |
| 5 | `tok.apply_chat_template(...)` 호출 | 기존 | **`enable_thinking=False` 인자 추가**: `tok.apply_chat_template(messages, tokenize=False, add_generation_prompt=True, enable_thinking=False)` |
| 6 | `run_inference()` 내 raw 후처리 | ` ``` ` 코드펜스만 strip | **`<think>...</think>` 블록 제거 추가** (extract_json_from_output 함수 사용) |
| 7 | `MAX_NEW_TOKENS` (env) | 4096 | **6144 권장 (안전 여유)**. enable_thinking=False 면 4096 으로도 OK 지만, 일부 long suite 위해 여유. |
| 8 | `STATUS_KEY` 별도화 (선택) | 같은 키 공유 가능 | qwen3 워커 / gemma4 워커 동시 운영 시 키 분리 |
| 9 | `IDLE_TIMEOUT_SEC` 같음 | - | - |

### 7.2 `server.py` 수정 (GCE L4 단일 서버용)

| # | 변경 | 새로 |
|---|---|---|
| 1 | `MODEL_DIR` (env) | `/opt/inference/qwen3-merged` (또는 로컬 outputs/...) |
| 2 | `GCS_MODEL_URI` (env) | `gs://.../outputs/qwen3-stage-a-v1-merged/` |
| 3 | `_load_model()` 내 VRAM 분기 | L4 24GB 라면 자동으로 4-bit 폴백 (기존 코드 그대로). bf16 풀로딩은 VRAM ≥ 20GB 라 L4 는 빡빡함 → 4-bit 또는 vLLM 사용 권장 |
| 4 | `_run_inference()` 내 `apply_chat_template` 호출 | `enable_thinking=False` 추가 |
| 5 | output 처리 | `<think>` strip 추가 |
| 6 | `MAX_NEW_TOKENS` | 6144 |
| 7 | system message | "You are a web QA scenario generator that strictly follows the QA execution contract. Output ONLY a single valid JSON object — no markdown fences, no extra text." (학습 시 사용한 것 그대로) |

**L4 24GB 에서 Qwen3-8B**: bf16 풀로딩 16GB + KV cache 4-6GB → 빡빡. **vLLM + FP8 quant 가 정답**. server.py 의 transformers 직접 로드는 4-bit 폴백 자동 동작 (`load_in_4bit` BnB).

### 7.3 `proxy.py` 수정 (대부분 변경 X)

| # | 변경 | 새로 |
|---|---|---|
| 1 | `MODEL_PFX` 또는 비슷한 env (워커가 사용하는 키) 일관성 | qwen3 환경변수 같은 prefix |
| 2 | `_VERTEX_JOB_DISPLAY_PREFIX` | `qwen3-inference-worker-` (Gemma 와 분리 시) |
| 3 | start_worker.sh 내 GCS prefix | qwen3-stage-a-v1-merged |

`proxy.py` 자체 로직은 GCS queue/result 패턴이라 모델과 무관. URL/job 명만 바꾸면 됨.

---

## 8. 출력 quality 사전 검증 (이식 후 첫 호출 체크)

이식 후 첫 호출 시 다음으로 sanity check:

1. **응답이 valid JSON 인가?**: `json.loads(text)` 성공해야 함. 실패 시 prompt format / chat_template / max_new_tokens 점검.
2. **`<think>` 블록이 출력에 섞여있는가?**: `enable_thinking=False` 가 적용 안 된 것. vLLM 이면 `chat_template_kwargs` 누락. HF 면 `apply_chat_template` 의 `enable_thinking` 인자 누락.
3. **suite 가 잘렸는가?**: max_new_tokens 부족. 6144 → 8192 로 증가.
4. **scenario 출력이 0 개인가?**: prompt 의 [CONTRACT] / [POLICY] / [INSTRUCTION] 누락. v2 학습 데이터의 user message format 정확히 재현.
5. **mojibake 출력인가?**: 학습 시 mojibake 정제 됐으니 모델은 안 깨짐. 입력 자체에 mojibake 있으면 그대로 모델로 들어가서 출력에 혼재. `compact_inputs.py` 의 mojibake fix 적용 확인.

---

## 9. 알려진 함정 (v2 학습 중 발견된 것들)

| # | 함정 | 대응 |
|---|---|---|
| 1 | Qwen3 chat template 가 `apply_chat_template` 없이 수동으로 작성하면 토큰 차이로 학습/추론 일치 안 됨 | 항상 `tokenizer.apply_chat_template` 사용 |
| 2 | `enable_thinking` 인자 누락 시 vLLM 의 default 가 True 일 수 있음 (버전별 다름) | 항상 명시 (`{"enable_thinking": False}`) |
| 3 | Qwen3-8B-FP8 base 위에 LoRA attach 시 `BitsAndBytesConfig` 와 충돌 (학습 시 발견) | 학습/추론 모두 non-FP8 base. FP8 가속은 vLLM dynamic quant 로. |
| 4 | vLLM 0.8+ 가 cu124 driver 요구 | L40S 환경이면 OK. A100 (cu121) 면 0.7.x 또는 빌드 |
| 5 | HF generate 에서 mixed thinking on/off batch 는 long thinking sample 이 batch lockup → batch=1 권장 | 또는 vLLM 사용 |
| 6 | tokenizer.padding_side default 가 "right" (Qwen3) → generation 깨짐 | `tokenizer.padding_side = "left"` 필수 |
| 7 | system message 가 학습 시와 다르면 분포 mismatch → 출력 quality ↓ | 학습 시 SYSTEM_TEXT 그대로 (위 §5) |

---

## 10. 빠른 시작 (벤치마크 명령)

이식 완료 검증용 1-shot 호출:

### vLLM (가장 빠름)
```bash
# 서버 띄우기
vllm serve outputs/qwen3-stage-a-v1/merged_model/ \
  --max-model-len 32768 --quantization fp8 --port 8000 &

# Python 호출
python -c "
from openai import OpenAI
client = OpenAI(base_url='http://localhost:8000/v1', api_key='dummy')
r = client.chat.completions.create(
    model='outputs/qwen3-stage-a-v1/merged_model',
    messages=[
        {'role':'system','content':'You are a web QA scenario generator that strictly follows the QA execution contract. Output ONLY a single valid JSON object — no markdown fences, no extra text.'},
        {'role':'user','content':'[CONTRACT]\n12 step types: goto, click, fill, ...\n\n[POLICY]\n{\"mix\":\"balanced\"}\n\n[SITE-SUMMARY]\n{\"site\":{\"name\":\"smoke\",\"rootHost\":\"example.com\"}}\n\n[ANALYSIS-SUMMARY]\n{\"pageBriefs\":[{\"normalizedPath\":\"/\"}]}\n\n[INSTRUCTION]\n위 사이트로 단 1개 smoke 시나리오 JSON 만 생성.'},
    ],
    temperature=0.7, top_p=0.8, max_tokens=2000,
    extra_body={'chat_template_kwargs': {'enable_thinking': False}},
)
print(r.choices[0].message.content)
"
```

### HF Transformers
```python
import json, re, torch
from transformers import AutoModelForCausalLM, AutoTokenizer

THINK_RE = re.compile(r"<think>.*?</think>", re.DOTALL)
MODEL = "outputs/qwen3-stage-a-v1/merged_model"
tok = AutoTokenizer.from_pretrained(MODEL); tok.padding_side="left"
mdl = AutoModelForCausalLM.from_pretrained(MODEL, torch_dtype=torch.bfloat16, device_map="auto")
mdl.eval()
prompt = tok.apply_chat_template(
    [{"role":"system","content":"You are a web QA scenario generator..."},
     {"role":"user","content":"[CONTRACT]\n...\n[INSTRUCTION]\n시나리오 1개만"}],
    tokenize=False, add_generation_prompt=True, enable_thinking=False,
)
inp = tok(prompt, return_tensors="pt").to(mdl.device)
with torch.no_grad():
    out = mdl.generate(**inp, max_new_tokens=2000, do_sample=True,
                       temperature=0.7, top_p=0.8,
                       pad_token_id=tok.pad_token_id, eos_token_id=tok.eos_token_id)
txt = tok.decode(out[0][inp["input_ids"].shape[1]:], skip_special_tokens=True)
clean = THINK_RE.sub("", txt).strip()
suite = json.loads(clean)
print("scenarios:", len(suite.get("scenarios", [])))
```

---

## 11. 추가 참고 자료 (v2 자산 — 그대로 import 가능)

| 파일 | 위치 | 용도 |
|---|---|---|
| `v2_compact_inputs.py` | `v2/scripts/` | 입력 압축 + mojibake 정제 (학습/추론 동일) |
| `v2_validate_suite.py` | `v2/scripts/` | suite JSON validator (출력 검증, 12+13+7 화이트리스트) |
| `v2/docs/contract_compact.md` | docs | QA Execution Contract 텍스트 (user message [CONTRACT] 섹션 내용) |
| `v2/docs/v3-qwen3-finetuning-plan.md` | docs | 학습 spec 전체 |
| `v2/docs/2026-05-04-stage-a-launch-log.md` | docs | 학습 중 발견된 issue 와 fix 모두 |
| `v2/docs/평가로그.md` | docs | 평가 시도 결과 (모델은 정상, 평가 인프라 한계) |

---

## 12. 마지막 — 1줄 요약

> **Qwen3-8B base + LoRA Stage A merged model 을 vLLM 으로 serve, `chat_template_kwargs.enable_thinking=False` 로 호출, 출력에서 `<think>...</think>` strip 후 JSON 파싱. 입력은 v2_compact_inputs.py 로 학습 시와 동일 압축. 시스템 메시지/[CONTRACT]/[POLICY]/[INSTRUCTION] 포맷 정확히 재현. L40S FP8 quant 로 ~10 ex/s 처리.**
