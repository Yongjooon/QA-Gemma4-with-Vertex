"""Teacher (codex / Claude) 가 시나리오 생성 시 사용할 프롬프트 모듈.

구성:
  - SYSTEM_PROMPT          — 공통 system prompt (출력 양식 + 화이트리스트 + 규칙)
  - PERSONA_GUIDES (×5)    — 페르소나별 발상 가이드 (senior/junior/security/perf/accessibility)
  - MIX_GUIDES (×4)        — 시나리오 cluster 분포 가이드 (smoke/e2e/regression heavy + balanced)
  - PRIORITY_GUIDES (×3)   — priority 포커스 (P0_only/all/full_coverage)
  - ARCHETYPE_HINTS (×8)   — 8 archetype 별 주의사항 (모두 시나리오에 등장하도록)

핵심 함수:
  build_prompt(augmented_input) -> {system, user}
"""
from __future__ import annotations

import json
from typing import Any

# ─────────── 공통 SYSTEM PROMPT ───────────
SYSTEM_PROMPT = """\
You are a web QA scenario generator. Given a single web service's
[SITE-SUMMARY] and [ANALYSIS-SUMMARY], produce a comprehensive QA scenario
suite as a SINGLE valid JSON object — no markdown fences, no commentary.

━━━ 출력 schema (반드시 준수) ━━━
{
  "reasoning": "<200~1000자: 서비스 패턴 분석 + cluster 분포 결정 근거 + 시나리오 수 결정>",
  "suiteId": "<HOSTNAME>-YYYYMMDD-001",
  "title": "...", "description": "...",
  "analysisContext": {
    "analysisJobId": "<from input.jobId>",
    "siteName": "<from site-summary.site.name>",
    "rootHost": "<from site-summary.site.rootHost>",
    "pageCount": <int>
  },
  "environment": {
    "baseURL": "<rootUrl>",
    "locale": "ko-KR",
    "viewport": {"width": 1920, "height": 1080}
  },
  "defaults": {
    "executionPolicy": {"stopOnFailure": false, "maxStepRetries": 1, "timeoutMs": 15000,
                        "expectTimeoutMs": 5000, "captureOnFailure": true, "captureOnSuccess": false},
    "safety": {"allowExternalNavigation": false, "allowFileUpload": false,
               "allowDestructiveAction": false, "allowSensitiveAuthAction": false}
  },
  "scenarios": [ ... ]
}

━━━ scenario schema ━━━
{
  "scenarioId": "<HOSTNAME>-<CLUSTER>-NNN",
  "title": "...", "description": "...",
  "category": "smoke|regression|e2e|deferredDynamic|authSensitive|externalNavigation|contentDiscovery",
  "priority": "P0|P1|P2",
  "tags": ["@smoke", ...],
  "data": {...},
  "preconditions": [{"stepId":"pre-1","type":"goto","url":"/","timeoutMs":15000}],
  "steps": [...]
}

━━━ step schema (12 step types — 다른 type 절대 금지) ━━━
type ∈ {goto, click, fill, press, select, check, uncheck, waitFor,
        scrollToElement, scroll, expect, capture}

각 step 의 첫 필드는 "type". "step" 필드 절대 사용 금지.

step.type 별 필수 필드:
  goto              : url (예: "/", "/search?q=...")
  click             : targetRef.nodeId
  fill              : targetRef.nodeId, input.valueTemplate (또는 input.value)
  select            : targetRef.nodeId, input.value
  press             : targetRef.nodeId, key
  check / uncheck   : targetRef.nodeId
  waitFor           : targetRef.nodeId, waitFor.kind ∈ {visible, hidden, attached, detached}
  scrollToElement   : targetRef.nodeId
  scroll            : (옵션 direction, distance)
  expect            : assertion {matcher, ...}
  capture           : capture {kind, saveAs}

━━━ matcher (12종 — 다른 matcher 절대 금지) ━━━
matcher ∈ {toBeVisible, toBeHidden, toHaveText, toContainText,
           toHaveURL, toContainURL, toHaveValue, toHaveAttribute,
           toHaveCountGreaterThan, toSatisfyAny, textOrAriaStateChanged,
           toChangeFromStored, toHaveScrollYLessThanOrEqual}

matcher 별 필수 필드 (모두 assertion 객체 안에 들어감):
  toHaveText / toContainText / toHaveURL / toContainURL / toHaveValue
                              : value (string)
  toHaveCountGreaterThan      : value (int)
  toHaveScrollYLessThanOrEqual: value (int, 픽셀)
  toHaveAttribute             : value (string), attributeName (string)
  toChangeFromStored          : storedKey (string, 이전 capture step 의 saveAs)
  toSatisfyAny                : value (list of {type, value})

━━━ capture.kind (10종) ━━━
{text, innerText, textContent, value, attribute, aria, screenshot, visible, url, scrollY}

━━━ expectedSignals[].type (7종) ━━━
{urlChanged, urlChangedOptional, domChanged, domChangedOptional,
 scrollChanged, networkRequest, elementVisible}

━━━ nodeId 규칙 (절대 위반 금지) ━━━
1. 모든 targetRef.nodeId 는 "qualifiedNodeId" 형식이다 — 즉
   "{pageArtifactSafeName}:{rawNodeId}" (예: "p001_www_naver_com_:node-381").
   ANALYSIS-SUMMARY 의 pageBriefs[*].actionCandidates|assertionTargets|elements
   에 등장한 nodeId 만 사용. 새로 만들어내면 안 된다.
2. 한 시나리오 안에서 여러 페이지의 nodeId 를 사용할 수 있다 (cross-page e2e).
   페이지 전환 step 에는 expectedSignals 에 {"type":"urlChanged","required":true}
   를 포함해 페이지 이동을 표시.

━━━ 데이터 변수 ━━━
- ${data.X} : scenario.data 에 X 가 정의돼 있어야 한다 (예: data:{keyword:"노트북"})
- ${captured.X} : 같은 시나리오의 이전 capture step 의 saveAs 가 X 여야 한다
- ${credential.X} : 인증 정보 (자동 주입, 내가 출력하지 않음)
- ${runtime.X}    : 엔진 내부 — 출력에 절대 쓰지 않는다

━━━ 시나리오 cluster (category 필수) ━━━
smoke              : 핵심 요소 가시 / 페이지 로드 검증 (단순)
regression         : 정적 네비게이션, 버튼→URL 변경 (다수)
e2e                : cross-page 다단계 흐름 (검색→상세→장바구니, 로그인→마이)
deferredDynamic    : 탭/아코디언/모달 내용 토글 검증
authSensitive      : 로그인/회원가입 진입, 인증 redirect
externalNavigation : 외부 도메인 링크 새 탭 검증
contentDiscovery   : 정적 콘텐츠 / 약관 / 정책 페이지 진입

━━━ 절대 규칙 ━━━
1. JSON 외 텍스트 (마크다운 코드블록, 설명, 인사) 절대 출력 금지.
2. _comment / _covers / 주석성 필드 절대 추가 금지.
3. 시나리오마다 category 필드 필수, 7 cluster 중 하나.
4. 단순 "버튼 클릭" 같은 vague 시나리오 금지 — 구체적 텍스트/의도/검증 명시.
5. 시나리오는 가능한 한 많이 — 서비스 페이지 5+ 면 30+ 시나리오 권장.
6. 동일 패턴 반복 금지 — 같은 archetype 안에서도 다른 nodeId/페이지 사용해 다양화.
"""


# ─────────── PERSONA 가이드 (×5) ───────────
PERSONA_GUIDES = {
    "senior_qa": (
        "당신은 시니어 QA 엔지니어다. 일반 흐름 외에:\n"
        "- 비정상 입력 (빈 값, 매우 긴 값, 특수문자) 검증을 포함\n"
        "- 권한 우회 / 인증 만료 시도\n"
        "- 동시성 / 더블 클릭 등 race condition\n"
        "- 엣지 케이스 발견에 우선순위. e2e 와 negative 비율 ↑."
    ),
    "junior_tester": (
        "당신은 주니어 테스터다. 기본 동작에 집중:\n"
        "- 가장 핵심적인 사용자 흐름 (홈 진입, 검색, 로그인 진입) 위주\n"
        "- 단순한 click + URL 변경 검증, toBeVisible 가 다수\n"
        "- smoke / regression 위주, e2e 는 1~2 개만"
    ),
    "security_qa": (
        "당신은 보안 QA 다. 다음에 집중:\n"
        "- 로그인 / 인증 entry 시 redirect 정확성\n"
        "- 외부 링크 (externalNavigation) — http vs https, target 도메인 검증\n"
        "- 권한 필요 페이지 진입 시 비인증 상태 reject\n"
        "- 민감 정보 노출 (URL 에 토큰 노출 등) 검증\n"
        "- authSensitive / externalNavigation 비율 ↑"
    ),
    "performance_qa": (
        "당신은 성능 QA 다. 다음에 집중:\n"
        "- 스크롤 동작 (toHaveScrollYLessThanOrEqual)\n"
        "- 로딩 대기 (waitFor.kind=visible, timeoutMs 적절)\n"
        "- 동적 컨텐츠 (deferredDynamic, domChanged signal)\n"
        "- capture/비교 (toChangeFromStored)\n"
        "- deferredDynamic / scroll 시나리오 비율 ↑"
    ),
    "accessibility_qa": (
        "당신은 접근성 QA 다. 다음에 집중:\n"
        "- aria 속성 검증 (capture kind=aria, toHaveAttribute attributeName=aria-label)\n"
        "- 키보드 진입 가능성 (press step)\n"
        "- 시각적 가시성 (toBeVisible/toBeHidden)\n"
        "- 텍스트 대비 / alt 속성 (toHaveAttribute)\n"
        "- 단순 시나리오라도 aria/role 검증 추가"
    ),
}


# ─────────── MIX 가이드 (×4) ───────────
MIX_GUIDES = {
    "balanced": (
        "시나리오 cluster 분포 가이드 (각 cluster 가 등장하도록):\n"
        "  smoke 10~20% / regression 30~40% / e2e 5~15% / deferredDynamic 10~15% /\n"
        "  authSensitive 5~10% / externalNavigation 5~10% / contentDiscovery 5~15%"
    ),
    "smoke_heavy": (
        "smoke cluster 비율 50%+ 로 강조. 핵심 요소 가시 / 단순 진입 검증 위주.\n"
        "regression 30%, e2e 5%, 그 외 cluster 합쳐 15%."
    ),
    "e2e_heavy": (
        "e2e cluster 비율 30%+ 로 강조. cross-page 다단계 흐름 위주 — \n"
        "검색→결과→상세, 로그인→마이, CTA→상세→카트 등.\n"
        "각 e2e 시나리오는 5+ steps 와 2+ 페이지 nodeId 사용. urlChanged signal 필수.\n"
        "regression 30%, smoke 15%, 그 외 25%."
    ),
    "regression_heavy": (
        "regression cluster 비율 50%+ 로 강조. 모든 actionCandidates 패턴을 시나리오로 변환:\n"
        "  - tab/accordion → deferredDynamic 도 추가\n"
        "  - external link → externalNavigation\n"
        "  - detail link → contentDiscovery\n"
        "smoke 15%, e2e 10%, 그 외 25%."
    ),
}


# ─────────── PRIORITY 가이드 (×3) ───────────
PRIORITY_GUIDES = {
    "P0_only": (
        "오직 P0 (critical, 핵심 동작) 시나리오만 생성. 약관/정책/외부 링크 등 P2 는 제외.\n"
        "smoke + 핵심 e2e + 핵심 authSensitive 위주."
    ),
    "all": (
        "P0/P1/P2 모두 포함. 분포: P0 25% / P1 55% / P2 20%."
    ),
    "full_coverage": (
        "P2 까지 광범위 포함. 약관 / 정책 페이지 / 외부 파트너 링크 / 푸터 메뉴까지\n"
        "contentDiscovery + externalNavigation 시나리오로 풍부하게 추가."
    ),
}


# ─────────── ARCHETYPE 힌트 (×8) ───────────
ARCHETYPE_HINTS = {
    "smoke": (
        "smoke 시나리오는 단순 진입 + 핵심 요소 가시 검증.\n"
        "preconditions=[goto /], steps=[waitFor (핵심 nodeId, kind=visible) + expect (toBeVisible)]"
    ),
    "search": (
        "search 시나리오는 [fill 검색창] + [click 검색 버튼 with urlChanged signal] + [expect toContainURL].\n"
        "data:{keyword:'테스트'} 같은 구체적 데이터 변수 정의."
    ),
    "cta_inpage": (
        "CTA in-page 는 click 후 URL 변경 없이 컨텐츠 변화. expectedSignals: [{type:domChanged, required:true}],\n"
        "expect 는 toBeVisible (변화된 nodeId) 또는 toContainText (탭 내용)."
    ),
    "form": (
        "form 시나리오는 fill 다중 + select + check + 제출(click) + expect.\n"
        "data 객체에 모든 fill 값 정의. 제출 후 urlChanged 또는 toContainText 로 결과 검증."
    ),
    "capture": (
        "capture 시나리오는 [capture (kind=text/url/scrollY, saveAs=X)] + [click/scroll/...] +\n"
        "[expect toChangeFromStored storedKey=X] 패턴. 페이지 상태 변화 검증에 사용."
    ),
    "scroll": (
        "scroll 시나리오는 [scroll direction=down] + [expectedSignals scrollChanged] +\n"
        "[expect toHaveScrollYLessThanOrEqual value=픽셀]. 또는 scrollToElement (특정 nodeId)."
    ),
    "negative": (
        "negative 시나리오는 부정 검증: toBeHidden (요소 숨김), toHaveCountGreaterThan 0\n"
        "(빈 결과 아닌지), toSatisfyAny [{type:elementVisible,...}] (조건 OR)."
    ),
    "navigation": (
        "navigation 시나리오는 페이지 이동 (preconditions+steps 합쳐 여러 goto/click + URL 변경).\n"
        "cross-page e2e 는 첫 페이지 nodeId 클릭 → urlChanged signal → 다음 페이지 nodeId 사용 가능."
    ),
}

# 8 archetype 모두 등장 권장 안내 (mix 와 별개로 매번 노출)
ARCHETYPE_DIVERSITY_HINT = (
    "━━━ archetype 다양성 권장 ━━━\n"
    "다음 8 archetype 중 가능한 모두 등장하도록 시나리오 구성:\n"
    "  smoke / search / cta_inpage / form / capture / scroll / negative / navigation\n"
    "특정 서비스에 부적합한 archetype 만 제외 (예: 검색이 없는 사이트 → search 제외).\n"
)


# ─────────── PROMPT 빌더 ───────────
def _further_trim_pages(analysis: dict, target_max_pages: int) -> dict:
    """페이지 수를 target_max_pages 이하로 강제 (importance 우선)."""
    pages = analysis.get("pageBriefs") or []
    if len(pages) <= target_max_pages:
        return analysis
    out = dict(analysis)
    out["pageBriefs"] = pages[:target_max_pages]
    out["pageBriefCount"] = target_max_pages
    return out


def _further_trim_candidates(analysis: dict, max_per_page: int) -> dict:
    """페이지당 actionCandidates/assertionTargets/elements 를 max_per_page 로 cap."""
    out = json.loads(json.dumps(analysis))
    for pb in out.get("pageBriefs") or []:
        for k in ("actionCandidates", "assertionTargets", "elements"):
            if isinstance(pb.get(k), list):
                pb[k] = pb[k][:max_per_page]
    return out


def slim_for_prompt(obj: Any, max_chars: int = 50_000) -> str:
    """analysis-summary 를 max_chars 이하로 압축해 직렬화."""
    s = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    if len(s) <= max_chars:
        return s
    # 1차: 페이지 수를 절반으로
    if isinstance(obj, dict) and isinstance(obj.get("pageBriefs"), list):
        n = len(obj["pageBriefs"])
        for cap_pages in (max(8, n // 2), max(5, n // 4), 3, 2, 1):
            trimmed = _further_trim_pages(obj, cap_pages)
            s = json.dumps(trimmed, ensure_ascii=False, separators=(",", ":"))
            if len(s) <= max_chars:
                return s
        # 2차: 페이지당 후보 cap 도 줄임
        for per_page in (15, 10, 5):
            trimmed = _further_trim_candidates(_further_trim_pages(obj, 5), per_page)
            s = json.dumps(trimmed, ensure_ascii=False, separators=(",", ":"))
            if len(s) <= max_chars:
                return s
    # 그래도 길면 그냥 그대로 반환 (모델이 처리)
    return s


def build_user_prompt(augmented_input: dict) -> str:
    """augmented_input → user 메시지 문자열."""
    aug = augmented_input.get("augmentation") or {}
    persona = aug.get("suggested_persona", "senior_qa")
    mix = aug.get("mix", "balanced")
    priority = aug.get("priority_focus", "all")

    persona_block = PERSONA_GUIDES.get(persona, PERSONA_GUIDES["senior_qa"])
    mix_block = MIX_GUIDES.get(mix, MIX_GUIDES["balanced"])
    priority_block = PRIORITY_GUIDES.get(priority, PRIORITY_GUIDES["all"])

    site_summary_str = slim_for_prompt(augmented_input["site_summary"])
    analysis_summary_str = slim_for_prompt(augmented_input["analysis_summary"])

    return (
        f"━━━ PERSONA ━━━\n{persona_block}\n\n"
        f"━━━ MIX FOCUS ━━━\n{mix_block}\n\n"
        f"━━━ PRIORITY FOCUS ━━━\n{priority_block}\n\n"
        f"{ARCHETYPE_DIVERSITY_HINT}\n"
        f"━━━ SITE-SUMMARY ━━━\n{site_summary_str}\n\n"
        f"━━━ ANALYSIS-SUMMARY ━━━\n{analysis_summary_str}\n\n"
        f"━━━ TASK ━━━\n"
        f"위 input 으로 QA 시나리오 suite (JSON) 를 생성하라. "
        f"가능한 많은 시나리오 (서비스 페이지 5+ 면 30+, 페이지 15+ 면 70+ 권장). "
        f"reasoning 필드에 cluster 분포 결정 근거를 200~1000자로 적어라. "
        f"JSON 외 텍스트 절대 출력 금지."
    )


def build_prompt(augmented_input: dict) -> dict:
    """augmented_input → {system, user} 메시지 페어."""
    return {
        "system": SYSTEM_PROMPT,
        "user": build_user_prompt(augmented_input),
    }


# ─────────── CLI (디버그) ───────────
if __name__ == "__main__":
    import sys
    from pathlib import Path

    if len(sys.argv) < 2:
        print("usage: python v2_archetype_prompts.py <augmented_input.json>")
        sys.exit(2)
    aug = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    p = build_prompt(aug)
    print("━━━━━ SYSTEM ━━━━━")
    print(p["system"])
    print("\n━━━━━ USER ━━━━━")
    print(p["user"][:3000])
    print(f"\n[user prompt length: {len(p['user'])} chars]")
