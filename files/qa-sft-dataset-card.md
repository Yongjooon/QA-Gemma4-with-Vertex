# QA Scenario Generation — SFT Dataset Card (MVP)

Gemma 계열 모델의 **Stage 2 파인튜닝** 을 위한 학습 데이터셋.
웹페이지 분석 결과(`final-report.json`)를 입력으로 받아, Playwright 기반 QA 실행 계약 v2.0 에 맞는 QA 시나리오 스위트(`QA-senario.json`)를 생성하도록 학습합니다.

---

## 1. 데이터셋 개요

| 항목 | 값 |
|---|---|
| Stage | 2 of 2 (Stage 1: mind2web 기반 웹 이해) |
| 원본 페어 | 2 (이커머스 1, 포털 1) |
| 생성 예제 총 수 | **26** (train 20, val 6) |
| 파일 포맷 | JSONL (HuggingFace `messages` 스키마) |
| 평균 입력 크기 | ~38,000 자 (~12,700 토큰) |
| 평균 출력 크기 | ~29,000 자 (~9,700 토큰) |
| 언어 | 한국어 + JSON |
| License | 내부용 (MVP) |

---

## 2. 파일 구성

```
qa-sft-train.jsonl              # 20개, 학습용
qa-sft-val.jsonl                # 6개,  검증용
qa-sft-train.with-meta.jsonl    # 디버그용 (meta 필드 포함)
qa-sft-val.with-meta.jsonl      # 디버그용
build-qa-sft-data.py            # 재현용 생성 스크립트
qa-sft-dataset-card.md          # 이 문서
```

각 레코드 스키마 (학습용):
```json
{
  "messages": [
    {"role": "user",      "content": "[instruction]\n\n[입력 final-report]\n{json}\n\n[지시]..."},
    {"role": "assistant", "content": "{QA-senario JSON 문자열}"}
  ]
}
```

디버그용 `.with-meta.jsonl` 은 `meta` 필드가 추가로 붙어있어 필터링·분석에 사용:
```json
{
  "meta": {
    "source_pair": 1 | 2,
    "domain_variant": "example-shop-a.com",
    "example_type": "full_suite" | "subset" | "single_scenario",
    "num_scenarios": 19,                    // full_suite/subset 일 때
    "focus": "검색 및 네거티브 케이스",      // subset 일 때
    "category": "search",                    // single_scenario 일 때
    "scenario_id": "SHOP-SEARCH-001"         // single_scenario 일 때
  }
}
```

---

## 3. Instruction 템플릿 (3종)

**A. Full suite 생성** (6개 예제)
계약의 12 스텝·13 매처·10 캡처·7 시그널을 모두 커버하는 종합 스위트 생성.

**B. Subset 생성** (8개 예제)
특정 영역(검색/네거티브, 네비게이션/섹션, SEO/접근성/성능, 위젯/풋터/로그인)에 집중한 스위트 생성. 모델이 "요구사항 기반 선택적 생성" 능력을 학습.

**C. Single scenario 생성** (12개 예제)
전체 final-report를 받고 특정 목표(예: "스크롤 동작 검증")에 해당하는 시나리오 **하나만** 생성. 짧은 출력이라 수렴 속도·안정성 확보에 유리 — MVP 단계 학습 안정성의 핵심.

---

## 4. 익명화(Anonymization) 전략

**문제**: 원본 2쌍이 각각 11번가·네이버 특정 사이트 데이터. 그대로 학습하면 모델이 "11번가 스타일" 또는 "네이버 스타일"에 과적합됨.

**해결**: 두 페어를 각각 3개 variant 로 익명화 확장.

| 치환 대상 | 원본 | → | Variant A / B / C |
|---|---|---|---|
| 도메인 메인 | `www.11st.co.kr` | → | `www.example-shop-a.com` / `www.example-mart-b.com` / `www.example-bazaar-c.com` |
| 도메인 메인 | `www.naver.com` | → | `www.example-portal-a.com` / `www.demo-portal-b.com` / `www.test-portal-c.com` |
| 서브도메인 | `search.11st.co.kr`, `search.naver.com` | → | `search.{variant_main}` |
| 브랜드 (한글) | `11번가` / `네이버` | → | `SampleShop` / `SamplePortal` |
| 브랜드 (영문) | `11ST` / `NAVER` | → | `SHOP` / `PORTALSITE` |
| jobId | 원본 timestamp | → | `JOB-ANON-ECOM-A` / `JOB-ANON-PORTAL-A` 등 |
| suiteId/scenarioId 접두사 | `11ST-*` / `NAVER-*` | → | `SHOP-*` / `PORTAL-*` |

**핵심 원칙**:
1. **구조 필드명은 절대 치환하지 않음** (`scenarioId`, `steps`, `matcher`, `nodeId`, `preconditions` 등 스키마 키워드 유지)
2. **페어의 input(final-report)과 output(QA-senario)을 동일 치환표로 함께 변환** → `analysisContext.analysisJobId` 같은 cross-reference 정합성 유지
3. **페이지 콘텐츠(heading, 뉴스 제목, 카테고리명 등)는 보존** — 한국어 텍스트 처리 패턴 학습을 유지하기 위해
4. **치환 순서 관리** — 긴 문자열(서브도메인 포함)을 먼저 치환해 부분 매칭 사고 방지 (예: `search.naver.com` 을 `naver.com` 보다 먼저 처리)

**검증 결과**: 생성된 26개 예제에서 원본 식별자(`11번가`, `NAVER`, `11st.co.kr`, `naver.com`, `navercorp`, 원본 jobId) **누출 0건**.

---

## 5. 데이터 증강(Augmentation) 구성

| 예제 타입 | 수량 | 생성 방식 |
|---|---|---|
| Full suite | 6 | 각 페어 × 3 variant |
| Subset | 8 | 각 페어 × 4 focus 그룹 (검색+네거티브, 네비+섹션, SEO+A11y+Perf, 위젯+풋터+로그인) |
| Single scenario | 12 | 각 페어에서 대표 시나리오 카테고리별 1개씩 추출, variant 순환 적용 |

**카테고리 분류 로직** (`classify_scenario`): scenarioId 패턴으로 14개 카테고리 자동 분류 (search, negative, navigation, scroll, element, form, seo, a11y, performance, footer, section, widget_link, login, content, misc).

---

## 6. 학습 권장 설정 (Gemma 계열)

> 사용자는 "Gemma4"를 지정했으나, 현재 공개된 최신 버전에 맞춰 동작하게 작성했습니다. Chat template 이 Gemma 2/3/4 공통이므로 모델 체크포인트만 교체하면 그대로 사용 가능합니다.

### 6.1 Chat template 적용

```python
from transformers import AutoTokenizer
tok = AutoTokenizer.from_pretrained("google/gemma-<version>-it")

def format_example(ex):
    # HF `apply_chat_template` 이 messages를 Gemma <start_of_turn> 포맷으로 변환
    return tok.apply_chat_template(ex["messages"], tokenize=False, add_generation_prompt=False)
```

### 6.2 권장 하이퍼파라미터 (MVP — 데이터 26개 기준)

| 파라미터 | 값 | 비고 |
|---|---|---|
| `learning_rate` | 5e-5 ~ 1e-4 | LoRA 기준. Full FT면 1e-5 |
| `per_device_train_batch_size` | 1 | long context 때문 |
| `gradient_accumulation_steps` | 4 ~ 8 | 유효 배치 크기 4~8 |
| `num_train_epochs` | 3 ~ 5 | 데이터가 적어 2 epoch 부터 overfit 위험 — val loss 관찰 필수 |
| `max_seq_length` | 32,000 ~ 40,000 | full_suite 예제 때문 (≥32K 필수) |
| `lr_scheduler_type` | `cosine` | |
| `warmup_ratio` | 0.05 | |
| `bf16` | `True` | A100/H100/RTX 4090+ |
| `optim` | `adamw_torch_fused` 또는 `paged_adamw_8bit` | |

### 6.3 LoRA 권장 설정 (MVP)

```python
from peft import LoraConfig
lora_cfg = LoraConfig(
    r=16,                 # MVP은 8~16이 적절, full FT 대비 수렴 속도 ↑
    lora_alpha=32,        # r의 2배
    target_modules=["q_proj", "k_proj", "v_proj", "o_proj",
                    "gate_proj", "up_proj", "down_proj"],
    lora_dropout=0.05,
    bias="none",
    task_type="CAUSAL_LM",
)
```

### 6.4 학습 예시 (TRL `SFTTrainer`)

```python
from trl import SFTConfig, SFTTrainer
from datasets import load_dataset

ds = load_dataset("json", data_files={
    "train": "qa-sft-train.jsonl",
    "val":   "qa-sft-val.jsonl",
})

cfg = SFTConfig(
    output_dir="./ckpt-qa-gen",
    per_device_train_batch_size=1,
    gradient_accumulation_steps=8,
    num_train_epochs=3,
    learning_rate=1e-4,
    lr_scheduler_type="cosine",
    warmup_ratio=0.05,
    bf16=True,
    logging_steps=1,
    save_strategy="epoch",
    eval_strategy="epoch",
    max_seq_length=40000,
    packing=False,                    # 긴 시퀀스 — packing 비권장
    dataset_kwargs={"skip_prepare_dataset": False},
)
trainer = SFTTrainer(
    model=model, peft_config=lora_cfg,
    args=cfg,
    train_dataset=ds["train"], eval_dataset=ds["val"],
    tokenizer=tok,
)
trainer.train()
```

### 6.5 메모리 팁

- 40K context 학습은 VRAM 집약적. 24GB GPU 에서는 **gradient checkpointing 필수** (`model.gradient_checkpointing_enable()`).
- FlashAttention-2 활성화 시 메모리·속도 모두 ~30% 개선.
- 여의치 않으면 **single_scenario 예제만 먼저 학습 → full_suite 예제 추가** 2단계 커리큘럼 권장.

---

## 7. 평가 방법

### 7.1 자동 평가 지표 (최소)

```python
import json
def evaluate_output(model_output_str, reference_obj):
    # 1. JSON 유효성
    try:
        pred = json.loads(model_output_str)
    except json.JSONDecodeError:
        return {"json_valid": 0}
    
    metrics = {"json_valid": 1}
    
    # 2. Required keys 존재
    if "scenarios" in pred or "steps" in pred:  # suite or single scenario
        metrics["has_required_root_keys"] = 1
    
    # 3. 스텝 타입 whitelist 준수
    ALLOWED_STEPS = {"goto","fill","click","expect","capture","scroll",
                     "scrollToElement","waitFor","select","check","uncheck","press"}
    all_steps = extract_all_steps(pred)
    metrics["step_type_compliance"] = (
        sum(1 for s in all_steps if s.get("type") in ALLOWED_STEPS) / max(len(all_steps), 1)
    )
    
    # 4. 매처 whitelist 준수
    ALLOWED_MATCHERS = {"toHaveURL","toContainURL","toBeVisible","toBeHidden",
                        "toHaveText","toContainText","toHaveValue","toHaveAttribute",
                        "toHaveCountGreaterThan","toChangeFromStored",
                        "textOrAriaStateChanged","toHaveScrollYLessThanOrEqual","toSatisfyAny"}
    # ... 동일 패턴
    
    # 5. `analysisContext.analysisJobId` 정합성 (input과 일치)
    # ... input 파싱해서 비교
    
    return metrics
```

### 7.2 권장 **Behavioral** 평가 (MVP 다음 단계)

실제 validator (`POST /qa/validate`) 를 호출해 모델 출력이 엔진에 의해 **"valid=true"** 로 받아들여지는 비율을 측정. 이게 결국 궁극적 타겟 지표.

### 7.3 Hold-out 테스트

val 셋 외에 **완전히 새로운 도메인**의 final-report 을 1~2개 준비해 zero-shot 성능을 체크 (예: 뉴스 사이트, 동영상 플랫폼). MVP 단계에서는 정식 평가보다 sanity check 용.

---

## 8. 알려진 한계 (MVP)

| # | 한계 | 영향 | 개선 방향 |
|---|---|---|---|
| 1 | **원본이 2쌍뿐** | 도메인 다양성 낮음 (이커머스·포털만) | 뉴스/블로그/SaaS 대시보드 원본 추가 |
| 2 | **한국어 편중** | 영어·중국어 등 다른 언어 페이지 성능 미보장 | 다국어 원본 확보 후 variant 추가 |
| 3 | **긴 컨텍스트 예제** | full_suite 예제 길이 30K+ 토큰 — 학습 비용 ↑ | Single scenario 예제 비중 증가로 커리큘럼 학습 |
| 4 | **인간 레이블 검증 없음** | 원본 suite 가 Claude로 생성된 것 — 실 엔진 실행 검증 전 | validator 연결해 보상 신호 수집 후 DPO |
| 5 | **Instruction 템플릿 3종만** | 실제 사용자 요청 다양성 대비 제한적 | 템플릿 수 확장 + paraphrase 증강 |
| 6 | **토큰 분포 편향** | `@virtual` 가상 시나리오(S6)가 single에서 제외됨 | 의도된 제외 — 실행 불가능 시나리오 학습 방지 |

---

## 9. 개선 로드맵 (MVP 이후)

1. **원본 확장**: 10+ 사이트 페어 수집 → 100+ 예제 규모
2. **Validator 통합 평가**: 출력을 실제 validator 에 돌려 통과율을 학습 지표로 사용
3. **Rejection sampling → DPO**: 모델 출력 중 validator 통과한 것만 선호 쌍으로 DPO 적용
4. **Multi-turn 지원**: "이 시나리오에 스텝 하나 더 추가해줘" 같은 후속 요청 처리
5. **Synthetic augmentation**: Stage 1 모델이 다양한 mock final-report 생성 → Stage 2 모델이 그에 대한 suite 생성

---

## 10. 재현 및 재생성

```bash
python3 build-qa-sft-data.py
# → 결정론적 (random.seed=42) — 동일 결과 재생성
```

원본 4개 파일(`final-report1.json`, `final-report2.json`, `QA_senario1.json`, `QA_senario2.json`)이 `/mnt/user-data/uploads/` 에 있어야 합니다. 원본 변경 시 스크립트 내 치환표(`build_ecom_replacements`, `build_portal_replacements`) 검토 필요.
