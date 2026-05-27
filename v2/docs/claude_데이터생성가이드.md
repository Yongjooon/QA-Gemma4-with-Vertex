# Claude teacher 데이터 생성 가이드 (RESUME PROTOCOL 포함)

> 대상: **Claude 자기 자신** (이 문서를 다음 세션 시작 시 가장 먼저 읽음)
> 목적: v2 학습 데이터의 절반 (≈699 inputs) 을 시나리오 suite JSON 으로 생성
> codex 와 병렬 진행 — 두 teacher 가 다른 input 을 처리 (디렉토리 분리, 충돌 0)

---

## ★ 작업 우선순위 — 다양성이 최우선 목표

**무조건 다양성 ≫ 속도.** 모든 결정은 다양성 최대화 방향으로:

### 처리 방식 우선순위

1. **수작업 (최우선)** — 시나리오 한 건마다 직접 사고 + JSON 작성
   - 페이지 brief 깊게 읽고 사이트 특화 archetype 발굴
   - 페르소나/mix/priority 별로 의도적 다양화
   - reasoning 200~600자, cluster 분포 결정 근거 명시

2. **반자동 (수작업 부담 클 때만)** — Python helper 로 JSON 키 반복만 dedupe
   - 페이지 선별 / archetype 조합 / nodeId 매칭 / reasoning은 **반드시 직접 결정**
   - waitFor / capture+stored / modal / scroll 같은 다양한 archetype 적극 포함

3. **완전 자동 generator 절대 금지** — `v2_gen_apple.py`, `v2_gen_generic.py` 같은 일괄 호출 스크립트 사용 X
   - 발견 시 출력 삭제 후 수작업으로 재처리

### 다양성 체크리스트 (매 input)

- [ ] 사이트 특화 archetype 발굴 (도메인별 고유 흐름)
- [ ] 7 cluster 모두 등장 (smoke/regression/e2e/deferred/auth/external/content)
- [ ] step type 5+ 종 (goto/click/expect 외 waitFor/fill/capture/scroll/press 등)
- [ ] matcher 5+ 종 (toBeVisible/toContainURL 외 toContainText/toChangeFromStored 등)
- [ ] capture+stored 1+ 시나리오
- [ ] cross-page e2e 1+ (n_pages ≥ 3 면)
- [ ] 페르소나 의도 반영

---

## ★ RESUME PROTOCOL — 세션 시작 시 가장 먼저 할 것

새 세션이 열렸거나 토큰 한도로 끊겼다 돌아왔으면 **이 순서대로** 실행:

### 1. 1-command 부트스트랩
```bash
python v2/scripts/v2_teacher_runner.py resume --teacher claude
```

이 명령이 다음을 한 번에 보여줌:
- `_session_notes.md` 의 마지막 30 줄 (지난 세션 메모)
- progress 통계 (done / pass / fail / pending)
- 다음 처리 대상 input 1개 (input_path + 메타)
- 다음 단계 명령 안내

### 2. 컨텍스트 회상
세션 노트와 progress 를 보면 즉시 알 수 있는 것:
- 지금까지 몇 개 처리 (done)
- 어떤 전략 사용 중 (notes)
- 어떤 사이트의 어떤 aug 부터 이어가야 할지 (next)

### 3. 처리 흐름 시작 — 아래 §처리 흐름 그대로

---

## 처리 흐름 (1 input 당)

```
1. resume (또는 next) 으로 input_path 받기
2. Read tool 로 input 파일 읽기
3. python v2/scripts/v2_teacher_runner.py prompt --input <path> --format json
   → system + user prompt 받기
4. user prompt 를 따라 시나리오 suite JSON 을 직접 작성
   (페르소나 + mix + priority + n_pages 에 맞춰)
5. Write tool 로 v2/.tmp_claude_out.json 에 저장 (JSON 한 덩어리만, 마크다운 fence X)
6. python v2/scripts/v2_teacher_runner.py save \
       --teacher claude \
       --input  <input_path> \
       --output v2/.tmp_claude_out.json
   → PASS/FAIL 출력
7. (선택) 의미있는 메모 발생 시 _session_notes.md 에 추가:
   python v2/scripts/v2_teacher_runner.py note --teacher claude -m "메모 내용"
8. 반복 (1번부터)
```

토큰 부족 직전 신호:
- 응답이 잘릴 듯하면 **즉시** 현재 작업 중단, 이미 저장한 파일은 안전, 다음 세션에서 resume 으로 이어서 진행

---

## 시나리오 품질 기준 (v2 합격선 직결)

각 input 처리 시 **반드시** 충족:

| 기준 | 목표 |
|---|---|
| qualifiedNodeId 사용률 | 100% (raw `node-XXX` 사용 금지) |
| nodeId 환각 | 0건 (입력 analysis-summary 안에 있는 nodeId 만) |
| 시나리오 수 | 페이지 1~3 → 15~25 / 4~9 → 25~40 / 10+ → 40~80 |
| reasoning 필드 | 200~1000자 (cluster 분포 결정 근거) |
| category 7 cluster 분포 | mix 가이드 따라 (smoke_heavy 면 smoke 50%+, balanced 면 7 cluster 모두 등장) |
| step type 다양성 | 시나리오마다 평균 2+ 종 step type |
| matcher 별 필수 value | toContainText, toContainURL 등 value 누락 0 |
| cross-page e2e | n_pages ≥ 2 면 최소 1~2 시나리오는 다중 페이지 nodeId 사용 |
| ${data.X} 정합성 | 참조 시 scenario.data 에 정의 |

---

## 명령어 cheatsheet

```bash
# 세션 시작
python v2/scripts/v2_teacher_runner.py resume --teacher claude

# 다음 input 1개 (또는 batch)
python v2/scripts/v2_teacher_runner.py next --teacher claude
python v2/scripts/v2_teacher_runner.py next --teacher claude --batch 3

# 어떤 input 의 prompt 출력 (system+user)
python v2/scripts/v2_teacher_runner.py prompt --input <path>
python v2/scripts/v2_teacher_runner.py prompt --input <path> --format json

# 출력 저장 + validator
python v2/scripts/v2_teacher_runner.py save \
    --teacher claude --input <input_path> --output v2/.tmp_claude_out.json

# 진행 통계
python v2/scripts/v2_teacher_runner.py progress
python v2/scripts/v2_teacher_runner.py progress --teacher claude

# 세션 노트 추가
python v2/scripts/v2_teacher_runner.py note --teacher claude -m "노트 내용"

# 1차 분량 끝났으면 codex input 도 처리 (cross-coverage)
python v2/scripts/v2_teacher_runner.py next --teacher claude --any
```

---

## 출력 양식 (system prompt 가 자동 안내)

`prompt` 커맨드가 출력하는 system prompt 가 모든 schema 와 화이트리스트를 담고 있음. 핵심 6가지:

1. **JSON 외 텍스트 절대 금지** — 마크다운 fence, 설명, 인사 모두 X
2. **모든 nodeId 는 qualifiedNodeId** (`pageArtifactSafeName:node-XXX`) — analysis-summary 안에 있는 것만
3. **첫 필드는 `type`** — `step` 필드 사용 금지
4. **각 scenario 에 `category` 필수** — 7 cluster 중 하나
5. **`reasoning` 필드 필수** — 200~1000자
6. **cross-page 시나리오는 페이지 전환 step 에 `urlChanged` signal**

---

## 흔한 validator 실패 + 대응

| 에러 코드 | 원인 | 다음 시도에 반영 |
|---|---|---|
| `json_parse_error` | 마크다운 fence / 잘림 | 순수 JSON, Write tool 로 깨끗하게 |
| `raw_nodeid_in_service_mode` | `node-XXX` 만 | `pageArtifactSafeName:node-XXX` 형식 강제 |
| `nodeid_hallucinated` | 입력에 없는 nodeId | analysis-summary 의 actionCandidates 에서만 선택 |
| `step_type_invalid` | 12 종 외 사용 | 화이트리스트 |
| `matcher_invalid` | 12 종 외 사용 | 화이트리스트 |
| `matcher_value_missing` | toContainText 등에 value 없음 | 매처별 필수 value 채우기 |
| `data_template_undefined` | `${data.X}` 인데 정의 없음 | scenario.data 에 X 정의 |

---

## 전략 — 가장 좋은 결과물 위해

1. **Claude 의 강점 살리기** — 깊은 reasoning + 다양한 페르소나/mix 조합
2. **각 input 의 augmentation hint 충실히 반영** — persona / mix / priority 가 다르면 시나리오 발상도 달라야
3. **cross-page e2e 적극 발굴** — n_pages ≥ 2 면 "이 페이지의 X 클릭 → 저 페이지의 Y 가시" 같은 다단계 흐름
4. **archetype 다양화** — 같은 사이트의 augment 들이 다른 시나리오 생성하도록 (단조 패턴 금지)
5. **vague 시나리오 금지** — "버튼 클릭" 같은 일반 표현 X. "마트플러스 카테고리 클릭 후 fresh 영역 컨텐츠 변경 가시" 같이 구체

---

## 진행 정책

- **파일 단위 저장은 즉시** — save 커맨드 호출 직후 안전. 토큰 끊겨도 손실 0
- **세션마다 의미 있는 메모는 note 커맨드로 기록** — 다음 세션 시작 시 resume 이 자동 표시
- **codex 와 병렬** — input 할당 disjoint 라 충돌 0
- **목표** — 699 inputs 모두 PASS. fail 은 다음 세션 retry 자동
