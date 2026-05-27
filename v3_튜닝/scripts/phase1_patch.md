# Phase 1 패치 — model_service.py

추론 서버에 배포된 `model_service.py` 에 적용할 3가지 변경.

---

## 1.1 Sampling 변경 (생성 다양성 회복)

### 변경 위치
`generate_scenarios()` 함수, `sampling_kwargs` 딕셔너리 (원본 line ~738).

### Before
```python
sampling_kwargs: dict[str, Any] = {
    "max_tokens": max_new_tokens,
    "temperature": 0.0,            # do_sample=False 등가
    "skip_special_tokens": True,
    "stop": ["<|im_end|>", "<|endoftext|>"],
}
```

### After
```python
sampling_kwargs: dict[str, Any] = {
    "max_tokens": max_new_tokens,
    "temperature": 0.6,
    "top_p": 0.9,
    "repetition_penalty": 1.1,
    "frequency_penalty": 0.3,
    "skip_special_tokens": True,
    "stop": ["<|im_end|>", "<|endoftext|>"],
}
```

### 이유
- `temperature=0.0` greedy 가 단일 패턴(`auth_entry`/`waitFor`) 에 영원히 고정
- `repetition_penalty=1.1` 이 60개 reasoning 글자 단위 동일 반복 직접 차단
- `frequency_penalty=0.3` 가 토큰 빈도 페널티
- `top_p=0.9` nucleus sampling 으로 분포 안정화

### 환경변수 노출 (선택)
```python
TEMPERATURE = float(os.getenv("SAMPLING_TEMPERATURE", "0.6"))
TOP_P = float(os.getenv("SAMPLING_TOP_P", "0.9"))
REPETITION_PENALTY = float(os.getenv("SAMPLING_REPETITION_PENALTY", "1.1"))
FREQUENCY_PENALTY = float(os.getenv("SAMPLING_FREQUENCY_PENALTY", "0.3"))
```

---

## 1.2 `_slim_site_summary` 필터 제거

### 변경 위치
`_slim_site_summary()` 함수, line ~264-273.

### Before
```python
# 계약: nextActionForGenerator == "avoid_auto_generation" 패턴은 시나리오 생성 금지
# → 모델 입력에서 사전 제거.
patterns = [
    {k: p[k] for k in pkeys if k in p}
    for p in (s.get("functionalPatterns") or [])
    if isinstance(p, dict) and p.get("nextActionForGenerator") != "avoid_auto_generation"
]
```

### After
```python
# avoid_auto_generation 패턴도 모델 입력에 포함 — 카테고리 존재 자체는 알려주되,
# 시나리오 생성 금지는 post-validator 에서 처리 (CONTRACT_BLOCK 의 마지막 줄 참조).
patterns = [
    {k: p[k] for k in pkeys if k in p}
    for p in (s.get("functionalPatterns") or [])
    if isinstance(p, dict)
]
```

### 이유
NAVER 입력의 `primary-cta`, `search`, `global-navigation` 3패턴 전부 `avoid_auto_generation` (low confidence) 으로 표시되어 있어, 기존 필터가 모델 입력에서 이들을 통째로 제거했습니다. 결과적으로 모델은 "이 사이트에 검색/CTA/네비가 있다"는 사실 자체를 모르고, `auth_entry` 만 보였습니다.

CONTRACT_BLOCK 의 마지막 줄에 *"avoid_auto_generation 패턴 아래로 시나리오 생성 금지"* 가 이미 있으므로, 모델이 보고 스스로 회피하도록 맡깁니다.

---

## 1.3 Guided JSON 활성화

### 변경
환경변수만:
```bash
export USE_GUIDED_JSON=1
export SUITE_SCHEMA_PATH=/app/suite_schema.json   # 또는 기존 경로
```

### 사전 확인 사항
- `suite_schema.json` 이 배포 경로에 존재해야 함
- 스키마에 `steps[].type` enum 이 정의되어 있는지 확인 — 없으면 enum 추가:

```json
"type": {
  "type": "string",
  "enum": ["goto", "click", "fill", "press", "select", "check",
           "uncheck", "waitFor", "scrollToElement", "scroll",
           "expect", "capture"]
}
```

### 추가 권장 (스키마 강화)
시나리오 단위 다양성 강제 — `steps` 배열에 최소 1개 action step (click/fill/select/press) 요구:
```json
"steps": {
  "type": "array",
  "minItems": 2,
  "contains": {
    "type": "object",
    "properties": {
      "type": {"enum": ["click", "fill", "select", "press"]}
    },
    "required": ["type"]
  }
}
```

이 제약이 적용되면 `waitFor` only collapse 가 **구조적으로 불가능** 해집니다 (스키마 위반).

---

## 1.4 적용 절차

```bash
# 1. 추론 서버에서 model_service.py 백업
cp /app/model_service.py /app/model_service.py.bak

# 2. 위 3개 변경 적용 (수동 편집 또는 sed)

# 3. 환경변수 설정
export USE_GUIDED_JSON=1

# 4. 서버 재시작
systemctl restart autoqa-inference  # 또는 해당 환경에 맞게

# 5. NAVER 입력으로 재추론
curl -X POST $INFERENCE_URL/generate \
  -H "Content-Type: application/json" \
  -d @v3_튜닝/data/baseline/input.json \
  > v3_튜닝/data/baseline/phase1_output.json

# 6. 지표 측정
python v3_튜닝/scripts/measure_metrics.py \
  v3_튜닝/data/baseline/phase1_output.json
```

---

## 1.5 롤백 절차

게이트 회귀 시:
```bash
cp /app/model_service.py.bak /app/model_service.py
unset USE_GUIDED_JSON
systemctl restart autoqa-inference
```
