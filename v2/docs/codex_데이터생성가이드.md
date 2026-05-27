# codex teacher 데이터 생성 가이드

> 대상: **codex 에이전트 (GPT-5.5)**
> 목적: v2 학습 데이터의 절반 (≈645 inputs) 을 codex 가 직접 처리해 시나리오 suite JSON 으로 변환
> 같은 작업을 Claude 가 병렬 처리 (≈699 inputs) — 따로 [v2/docs/claude_데이터생성가이드.md](claude_데이터생성가이드.md) 참조

---

## 0. 한 줄 요약

**`v2/scripts/v2_teacher_runner.py next` 로 다음 input 받기 → prompt 따라 시나리오 suite JSON 생성 → `save` 로 저장. 반복.** 모든 작업은 resumable — 이미 처리된 input 은 자동 skip.

---

## ★ 0.1 작업 우선순위 — 다양성이 최우선 목표

**무조건 다양성 ≫ 속도.** 모든 결정은 다양성을 최대화하는 방향으로:

### 처리 방식 우선순위 (반드시 이 순서로)

1. **수작업 (최우선)** — 시나리오 한 건마다 직접 사고하고 작성
   - 페이지 brief 를 깊게 읽고 사이트 특화 archetype 발굴
   - 페르소나/mix/priority 별로 의도적 다양화
   - reasoning 200~600자, cluster 분포 결정 근거 명시
   - JSON 텍스트 직접 타이핑 (template 회피)

2. **반자동 (수작업 부담 클 때만 허용)** — 사이트 특성 직접 분석 + Python 로 JSON 키 반복 자동화
   - 페이지 선별 / archetype 조합 / nodeId 매칭은 **반드시 직접 결정**
   - JSON 키의 반복 구조만 Python helper 로 dedupe 허용
   - reasoning 은 직접 작성 (template 금지)
   - waitFor / capture+stored / modal / scroll 같은 다양한 archetype 적극 포함

3. **완전 자동 generator 사용 절대 금지** — `v2_gen_apple.py`, `v2_gen_generic.py` 같은 단일 호출로 완성하는 스크립트 사용 X
   - 이유: 모든 페이지에 동일 template 적용해 다양성 ★ 부족 (waitFor, capture, modal archetype 결여)
   - 발견 시 해당 출력 삭제 후 수작업으로 재처리

### 다양성 체크리스트 (각 input 처리 시)

매 시나리오 suite 작성 전 자문:
- [ ] 사이트 고유의 archetype 을 발굴했는가? (예: 굿닥 → 병원 예약, Apple → carousel/Apple Store 계정)
- [ ] 7 cluster (smoke/regression/e2e/deferredDynamic/authSensitive/externalNavigation/contentDiscovery) 모두 등장하는가?
- [ ] step type 다양성 — goto/click/expect 외에 **waitFor / fill / capture / scroll / press** 도 등장하는가?
- [ ] matcher 다양성 — toBeVisible/toContainURL 외에 **toContainText / toHaveValue / toChangeFromStored / toHaveAttribute / toBeHidden** 등도 사용하는가?
- [ ] capture+stored 패턴 (1+ 시나리오) — URL/text capture 후 toChangeFromStored 비교
- [ ] cross-page e2e (n_pages ≥ 3 면 1+ 시나리오) — 한 시나리오 안에서 여러 페이지 nodeId 활용
- [ ] 페르소나 반영 — security_qa 면 인증 일관성, performance_qa 면 timeout/scroll, accessibility_qa 면 다중 노드 가시 등

위 6가지 중 4개 이상 충족 안 되면 시나리오 보강 후 save.

---

## 1. 작업 흐름 (codex agent loop)

```
1. python v2/scripts/v2_teacher_runner.py next --teacher codex --batch 3
   → 처리할 input 3개의 메타 (path, site, augmentation hints) 출력

2. 각 input 마다:
   a. python v2/scripts/v2_teacher_runner.py prompt --input <input_path>
      → system prompt + user prompt 출력
   b. codex 의 자기 brain 으로 시스템/유저 프롬프트를 따라 시나리오 suite JSON 생성
      (codex 가 직접 LLM 추론)
   c. 생성한 JSON 을 임시 파일 또는 다음 명령으로 저장:
        echo '<JSON>' > /tmp/codex_out.json
   d. python v2/scripts/v2_teacher_runner.py save \
        --teacher codex \
        --input <input_path> \
        --output /tmp/codex_out.json
      → validator 실행 + v2/data/teacher_outputs/codex/{site}/{aug_id}.json 저장
      → PASS/FAIL 출력. FAIL 이어도 저장됨 (재시도는 별도)

3. 다음 batch 로 반복 (1번 부터). 진행 상태는 자동 추적 (resumable).
```

---

## 2. 명령어 cheatsheet

```bash
# 다음 처리 대상 1개 보기
python v2/scripts/v2_teacher_runner.py next --teacher codex

# 다음 5개 보기 (batch)
python v2/scripts/v2_teacher_runner.py next --teacher codex --batch 5

# 한 input 의 prompt 출력 (text)
python v2/scripts/v2_teacher_runner.py prompt \
    --input v2/data/teacher_inputs/naver/aug000.json

# 한 input 의 prompt 출력 (json — system/user 키)
python v2/scripts/v2_teacher_runner.py prompt \
    --input v2/data/teacher_inputs/naver/aug000.json --format json

# 출력 저장 + 자동 validator
python v2/scripts/v2_teacher_runner.py save \
    --teacher codex \
    --input  v2/data/teacher_inputs/naver/aug000.json \
    --output /tmp/codex_out.json

# 진행 통계 (codex + claude)
python v2/scripts/v2_teacher_runner.py progress

# codex 만
python v2/scripts/v2_teacher_runner.py progress --teacher codex

# 입력 분포 (어떤 사이트에 input 이 얼마나 있는지)
python v2/scripts/v2_teacher_runner.py assignments
```

---

## 3. 시나리오 suite JSON 생성 시 핵심 규칙

`prompt` 커맨드가 출력하는 system prompt 가 모든 규칙을 담고 있다. 핵심 6가지만 다시 강조:

1. **JSON 외 텍스트 절대 금지** — 마크다운 코드블록, 설명, 인사 모두 제외. JSON 한 덩어리만 출력.
2. **모든 nodeId 는 qualifiedNodeId 형식** — `pageArtifactSafeName:node-XXX` (예: `p001_www_naver_com_:node-381`). ANALYSIS-SUMMARY 의 `pageBriefs[*].actionCandidates|assertionTargets|elements` 안에 등장한 nodeId 만 사용. 새로 만들면 안 됨.
3. **첫 필드는 `type` 이다** — `step` 필드 사용 금지.
4. **scenario 마다 `category` 필수** — 7 cluster 중 하나 (smoke/regression/e2e/deferredDynamic/authSensitive/externalNavigation/contentDiscovery).

### 3.1 다양성 강제 — 단조로운 패턴 금지

같은 구조의 시나리오가 반복되면 학습 데이터로서 가치가 떨어진다. 매 input 마다:

**Step type 다양화 (12종 중 최소 5종 사용)**
- 모든 시나리오가 `goto + click + expect` 만 가지면 reject 대상
- `waitFor` (페이지 진입 후 loading 검증) 적극 활용
- `capture` (URL/text 저장) + `expect toChangeFromStored` 페어 활용
- `scroll` / `scrollToElement` (스크롤 검증)
- `fill` + `select` + `check` 폼 시나리오 (form 패턴 발견 시)
- `press` (키보드 진입 — accessibility_qa 페르소나)

**Matcher 다양화 (12종 중 최소 5종 사용)**
- toBeVisible 만 반복하면 안 됨
- `toContainText` (텍스트 매칭) — brief 의 실제 텍스트 활용
- `toHaveAttribute` (aria-label, href 등)
- `toHaveValue` (input 값 검증)
- `toBeHidden` (네거티브 — 숨김 검증)
- `toHaveCountGreaterThan` (요소 개수)
- `toChangeFromStored` (capture 비교)
- `toHaveScrollYLessThanOrEqual` (스크롤 위치)

**사이트 특화 archetype 발굴**
같은 cluster 안에서도 사이트마다 다른 시나리오. 예시:
- 쇼핑몰: 검색→결과→상세→장바구니 cross-page e2e
- 헬스케어 (굿닥): 병원 검색 → 예약 진입
- OTT (Netflix): 비디오 플레이어 진입, 마이리스트
- 지도 (네이버 지도): 장소 검색, 길찾기, 리뷰
- 게임 (Steam): 카테고리 → 상세 → 카트
- 위키: 검색 → 기사 → 토론 페이지
- 커뮤니티 (더쿠): 글 리스트 → 글 상세 → 댓글
- 금융 (카카오뱅크): 이체, 잔액조회, 카드 등록

**페르소나별 의도 강화**
- senior_qa: 엣지 케이스, 비정상 입력, 다중 노드 일관성
- junior_tester: 단순 smoke, 핵심 흐름만
- security_qa: 인증 redirect 일관성, 외부 도메인 검증, 다중 로그인 노드
- performance_qa: timeout 다양화, scroll, deferred loading
- accessibility_qa: aria, 시각적 가시, 키보드 진입, 다중 노드 가시

**cross-page e2e (n_pages ≥ 3 일 때 필수 1개+)**
한 시나리오 안에서 여러 페이지 nodeId 사용:
- 페이지 A 의 click → urlChanged signal → 페이지 B 의 nodeId 검증

### 3.2 처리 방식 — 수작업 우선

§0.1 의 우선순위 따른다:
1. **수작업** (시나리오 한 건마다 직접 사고) — 무조건 우선
2. **반자동** (Python helper 로 JSON 키 반복만 dedupe) — 수작업 부담 클 때만
3. **완전 자동 generator 절대 금지** — `v2_gen_*.py` 같은 일괄 생성 X

체크: 출력의 reasoning 이 100자 미만이거나 모든 시나리오가 똑같은 step 구조면 자동 generator 사용한 것 → 삭제 후 수작업 재시도.
5. **reasoning 필드 필수** — 200~1000자, cluster 분포 결정 근거를 적는다.
6. **cross-page 시나리오는 페이지 전환 step 에 `urlChanged` signal** 명시.

자세한 schema 는 system prompt 안에 포함되어 있음.

---

## 4. augmentation 힌트 활용

`next` 가 출력하는 input 메타에는:

| 필드 | 의미 |
|---|---|
| `subset_size` | 페이지 수 규모 (small/medium/large/all) |
| `mix` | cluster 분포 강조 (smoke_heavy / e2e_heavy / regression_heavy / balanced) |
| `priority_focus` | priority 강조 (P0_only / all / full_coverage) |
| `suggested_persona` | 페르소나 (senior_qa / junior_tester / security_qa / performance_qa / accessibility_qa) |
| `suggested_temperature` | 0.3 / 0.7 / 1.0 — codex 가 sampling temperature 로 사용 |
| `n_pages` | 이 input 의 페이지 수 |

**user prompt 안에 PERSONA / MIX / PRIORITY 가이드가 자동 포함**되어 있으니 그대로 따르면 됨. temperature 만 codex 자체 sampling 옵션으로 적용.

---

## 5. 시나리오 수 권장값

| n_pages | 최소 시나리오 | 권장 시나리오 |
|---|---|---|
| 1~3 | 15 | 20~30 |
| 4~9 | 25 | 35~50 |
| 10~20 | 40 | 60~100 |
| 21+ | 70 | 120+ |

**최대한 많이** 생성하되 vague (vague 시나리오 = "버튼 클릭", "페이지 진입") 는 금지. 각 시나리오는 구체적 nodeId + 의도 + 검증을 담아야 함.

---

## 6. 실패 / retry

`save` 명령이 FAIL 출력하면 (validator 통과 못함) 해당 output 은 저장되지만 retry 대상으로 표시됨. 다음 `next` 호출 시 다시 후보로 등장 (is_completed 가 False).

흔한 실패 원인 + 대응:

| validator 에러 코드 | 원인 | 수정 |
|---|---|---|
| `json_parse_error` | JSON 형식 깨짐 / 마크다운 fence | 코드블록 제거하고 순수 JSON 만 출력 |
| `raw_nodeid_in_service_mode` | `node-XXX` 만 (page prefix 없음) | qualifiedNodeId (`page:node-XXX`) 사용 |
| `nodeid_hallucinated` | 입력에 없는 nodeId | analysis-summary 안의 nodeId 만 사용 |
| `step_type_invalid` | 12 step type 외 사용 | whitelist 만 사용 |
| `matcher_invalid` | 13 matcher 외 사용 | whitelist 만 사용 |
| `matcher_value_missing` | toContainText 등에 value 누락 | 매처별 필수 필드 채우기 |
| `data_template_undefined` | `${data.X}` 인데 `scenario.data.X` 없음 | data 객체에 X 정의 |
| `category_invalid` | 7 cluster 외 category | smoke/regression/e2e/... 중 하나 |

---

## 7. batch 사이즈 / 세션 관리

- 한 번에 1~5 inputs 처리 권장
- 큰 input (n_pages >= 20) 은 1개씩 처리 (생성 출력이 길어 시간 소요)
- 작은 input (n_pages <= 3) 은 5개 batch 처리 가능
- 중간에 끊겨도 OK — 다음 세션에서 `next` 다시 호출하면 처리 안 된 것부터 이어서

---

## 8. 작업 종료 신호

다음 명령이 "no pending inputs" 출력하면 codex 측 작업 완료:
```bash
python v2/scripts/v2_teacher_runner.py next --teacher codex
```

이때:
```bash
python v2/scripts/v2_teacher_runner.py progress --teacher codex
```
의 done = total, fail = 0 인지 확인. fail 이 있으면 retry 차례.

---

## 9. 다른 teacher 도와주기 (선택)

codex 가 자기 batch 끝났는데 Claude 쪽이 아직 남았으면:
```bash
python v2/scripts/v2_teacher_runner.py next --teacher codex --any
```
`--any` 플래그는 suggested_teacher 무시하고 모든 pending 을 보여준다. 이 경우 처리한 출력은 여전히 `v2/data/teacher_outputs/codex/...` 에 저장됨.

---

## 10. 문제 발생 시

- `prompt` 가 너무 큰 prompt 출력 (예: 50K char+) — 정상. v2_archetype_prompts.py 가 16K seq 안에 들어가도록 자동 압축. 하지만 너무 길면 codex 가 자체 context 한도로 거부할 수 있음 → `--batch 1` 사용.
- `save` 가 `missing file(s)` 에러 — output 파일이 codex 쪽 경로에 안 만들어진 것. 다시 저장.
- 검증 실패가 다수 발생 → docs/v2학습계획.md §5 의 "구체성 강제 규칙" 다시 참고.
