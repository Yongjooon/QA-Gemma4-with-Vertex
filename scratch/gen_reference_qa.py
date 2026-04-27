"""
Reference QA suite generator (Stage 2 학습 정답 데이터).

INPUT  : qa 분석/p{NNN}_*/scenario-brief.json + qa 분석/site-summary.json
OUTPUT : qa 분석/p{NNN}_*/reference-qa.json (학습용 정답)

규칙:
- contract_compact.md 의 화이트리스트만 사용
- _comment / _covers 등 학습 무의미 메타 일체 금지
- autoScenarioEligible=true 후보 우선 → 매처/시그널 다양성 확보
- 시나리오 ≥ 4, 가능하면 12 step type / 13 matcher 자주 분산
- 출력 포맷은 자체 validator 통과
"""
from __future__ import annotations
import json
import re
from pathlib import Path
from typing import Any

BASE = Path(r"c:/Users/SSAFY/Documents/A101 테스트/vertex_Gemma4/qa 분석")

# ─── whitelist ─────────────────────────────────────────────────
STEP_TYPES = {"goto","fill","click","expect","capture","scroll","scrollToElement","waitFor","select","check","uncheck","press"}
MATCHERS   = {"toHaveURL","toContainURL","toBeVisible","toBeHidden","toHaveText","toContainText","toHaveValue","toHaveAttribute","toHaveCountGreaterThan","toChangeFromStored","textOrAriaStateChanged","toHaveScrollYLessThanOrEqual","toSatisfyAny"}
CAP_KINDS  = {"text","innerText","textContent","value","attribute","aria","screenshot","visible","url","scrollY"}
SIGNALS    = {"urlChanged","urlChangedOptional","networkRequest","domChanged","domChangedOptional","scrollChanged","elementVisible"}
SCROLL_DIR = {"up","down","left","right"}

# ─── helpers ───────────────────────────────────────────────────
def page_key(page_dirname: str) -> str:
    """p001_www_gmarket_co_kr_ → 'P001'"""
    m = re.match(r"p(\d+)_", page_dirname)
    return "P" + (m.group(1) if m else "X").zfill(3)

def derive_baseurl(host: str) -> str:
    return f"https://{host}"

def path_only(url: str) -> str:
    """https://www.gmarket.co.kr/n/biz?x=1 → '/n/biz?x=1'"""
    m = re.match(r"https?://[^/]+(.*)", url)
    return m.group(1) if m else "/"

def is_external(target_url: str, base_host: str) -> bool:
    if not target_url: return False
    m = re.match(r"https?://([^/]+)", target_url)
    return bool(m and m.group(1) != base_host)

def fallback_for(category: str, text: str = "") -> dict[str, str]:
    """Best-guess locatorFallback when nodeId resolution fails."""
    if text:
        return {"strategy": "text", "value": text[:60]}
    if category == "search":
        return {"strategy": "css", "value": "input[type='search'], input[type='text'][name*='search']"}
    if category == "login":
        return {"strategy": "text", "value": "로그인"}
    if category == "checkbox":
        return {"strategy": "css", "value": "input[type='checkbox']"}
    if category == "link":
        return {"strategy": "css", "value": "a[href]"}
    return {"strategy": "css", "value": "body"}


# ─── builders for individual scenario archetypes ──────────────
def precondition_goto(path: str, name: str = "페이지 진입") -> dict[str, Any]:
    return {"stepId":"pre-1","type":"goto","name":name,"url":path,"timeoutMs":15000}

def step_waitfor_visible(node: str | None, fb: dict, label: str, timeout: int = 8000) -> dict:
    s = {"stepId":f"s-wait-{node or 'x'}","type":"waitFor","name":label,
         "targetRef":({"nodeId":node} if node else {}),
         "resolution":{"preferred":"analysisRef" if node else "locatorFallback","locatorFallback":fb},
         "waitFor":{"kind":"visible"},
         "expectedSignals":[{"type":"elementVisible","required":True}],
         "timeoutMs":timeout}
    return s

def step_expect_visible(node: str | None, fb: dict, label: str) -> dict:
    return {"stepId":f"s-exp-vis-{node or 'x'}","type":"expect","name":label,
            "assertion":{"matcher":"toBeVisible","targetRef":({"nodeId":node} if node else {}),
                         "resolution":{"preferred":"analysisRef" if node else "locatorFallback","locatorFallback":fb}}}

def step_capture(node: str | None, fb: dict, kind: str, save_as: str, attribute_name: str | None = None) -> dict:
    cap = {"kind": kind, "saveAs": save_as}
    if kind == "attribute":
        cap["attributeName"] = attribute_name or "href"
    return {"stepId":f"s-cap-{kind}-{save_as}","type":"capture","name":f"{kind} 캡처",
            "targetRef":({"nodeId":node} if node else {}),
            "resolution":{"preferred":"analysisRef" if node else "locatorFallback","locatorFallback":fb},
            "capture": cap}

def step_click(node: str | None, fb: dict, label: str, signals: list[dict] | None = None, timeout: int = 8000) -> dict:
    s = {"stepId":f"s-click-{node or 'x'}","type":"click","name":label,
         "targetRef":({"nodeId":node} if node else {}),
         "resolution":{"preferred":"analysisRef" if node else "locatorFallback","locatorFallback":fb},
         "timeoutMs": timeout}
    if signals: s["expectedSignals"] = signals
    return s

def step_fill(node: str | None, fb: dict, value_template: str, label: str = "입력") -> dict:
    return {"stepId":f"s-fill-{node or 'x'}","type":"fill","name":label,
            "targetRef":({"nodeId":node} if node else {}),
            "resolution":{"preferred":"analysisRef" if node else "locatorFallback","locatorFallback":fb},
            "input":{"valueTemplate":value_template},"timeoutMs":5000}

def step_press_enter(node: str | None, fb: dict) -> dict:
    return {"stepId":f"s-press-{node or 'x'}","type":"press","name":"Enter 키",
            "targetRef":({"nodeId":node} if node else {}),
            "resolution":{"preferred":"analysisRef" if node else "locatorFallback","locatorFallback":fb},
            "key":"Enter",
            "expectedSignals":[{"type":"urlChangedOptional","required":False}]}

def step_expect_url_contains(value: str) -> dict:
    return {"stepId":f"s-exp-url-{value[:10]}","type":"expect","name":f"URL 포함 — {value}",
            "assertion":{"matcher":"toContainURL","value":value}}

def step_expect_attr(node: str | None, fb: dict, attr: str, value: str) -> dict:
    return {"stepId":f"s-exp-attr-{attr}","type":"expect","name":f"{attr} 속성 검증",
            "assertion":{"matcher":"toHaveAttribute","attribute":attr,"value":value,
                         "targetRef":({"nodeId":node} if node else {}),
                         "resolution":{"preferred":"analysisRef" if node else "locatorFallback","locatorFallback":fb}}}

def step_expect_text(node: str | None, fb: dict, value: str) -> dict:
    return {"stepId":f"s-exp-text","type":"expect","name":f"텍스트 일치 — {value[:20]}",
            "assertion":{"matcher":"toHaveText","value":value,
                         "targetRef":({"nodeId":node} if node else {}),
                         "resolution":{"preferred":"analysisRef" if node else "locatorFallback","locatorFallback":fb}}}

def step_expect_contain_text(node: str | None, fb: dict, value: str) -> dict:
    return {"stepId":f"s-exp-ctxt","type":"expect","name":f"텍스트 포함 — {value[:20]}",
            "assertion":{"matcher":"toContainText","value":value,
                         "targetRef":({"nodeId":node} if node else {}),
                         "resolution":{"preferred":"analysisRef" if node else "locatorFallback","locatorFallback":fb}}}

def step_expect_count(fb: dict, gt: int) -> dict:
    return {"stepId":f"s-exp-count","type":"expect","name":f"카운트 > {gt}",
            "assertion":{"matcher":"toHaveCountGreaterThan","value":gt,
                         "targetRef":{},"resolution":{"preferred":"locatorFallback","locatorFallback":fb}}}

def step_expect_satisfy_any(values: list[dict]) -> dict:
    return {"stepId":f"s-exp-any","type":"expect","name":"조건 중 하나 충족",
            "assertion":{"matcher":"toSatisfyAny","value":values}}

def step_scroll(direction: str, by: int) -> dict:
    return {"stepId":f"s-scroll-{direction}","type":"scroll","name":f"{by}px {direction}",
            "scroll":{"direction":direction,"by":by}}

def step_scroll_to(node: str | None, fb: dict) -> dict:
    return {"stepId":f"s-scrollto","type":"scrollToElement","name":"요소까지 스크롤",
            "targetRef":({"nodeId":node} if node else {}),
            "resolution":{"preferred":"analysisRef" if node else "locatorFallback","locatorFallback":fb}}

def step_expect_scrollY_lte(value: int) -> dict:
    return {"stepId":f"s-exp-scrollY","type":"expect","name":f"scrollY ≤ {value}",
            "assertion":{"matcher":"toHaveScrollYLessThanOrEqual","value":value}}


# ─── per-page scenario assembler ──────────────────────────────
def assemble_for_page(brief: dict, pkey: str) -> dict:
    page = brief["page"]
    base_host = page["hostname"]
    norm_path = page["normalizedPath"] or "/"
    cands = brief.get("actionCandidates", [])
    auto = [c for c in cands if c.get("autoScenarioEligible")]

    # baseURL 안전 정책 — 외부 도메인이 등장하면 allow
    has_external = any(is_external(c.get("targetUrl",""), base_host) for c in auto)

    suite: dict[str, Any] = {
        "suiteId": f"{pkey}-COMPREHENSIVE-QA-001",
        "title": f"{pkey} {page.get('title','')} QA 스위트",
        "description": f"{page.get('title','')} ({norm_path}) 기반 회귀 스위트",
        "analysisContext": {
            "analysisJobId": brief.get("jobId",""),
            "finalUrl": page.get("url",""),
            "pageTitle": page.get("title",""),
        },
        "environment": {
            "baseURL": derive_baseurl(base_host),
            "locale": "ko-KR",
            "timezoneId": "Asia/Seoul",
            "viewport": {"width":1920,"height":1080},
        },
        "defaults": {
            "executionPolicy": {"stopOnFailure":False,"maxStepRetries":1,"timeoutMs":15000,
                                "expectTimeoutMs":5000,"captureOnFailure":True,"captureOnSuccess":False},
            "reporting": {"attachStepInputs":True,"attachResolvedTargets":True,"saveTrace":True,
                          "saveVideoOnFailure":True,"saveScreenshotOnFailure":True},
            "safety": {"allowExternalNavigation": has_external,
                       "allowFileUpload":False,"allowDestructiveAction":False,"allowSensitiveAuthAction":False},
        },
        "scenarios": [],
    }

    sid_counter = 0
    def next_sid(tag: str) -> str:
        nonlocal sid_counter
        sid_counter += 1
        return f"{pkey}-{tag}-{sid_counter:03d}"

    # ─── Scenario 1: 페이지 진입 + 메인 콘텐츠 가시 검증 + scrollY 확인 ───
    if cands:
        suite["scenarios"].append({
            "scenarioId": next_sid("LOAD"),
            "title": "페이지 로드 후 메인 콘텐츠 가시화",
            "priority": "P0",
            "tags": ["@smoke","@load"],
            "preconditions": [precondition_goto(norm_path)],
            "steps": [
                step_expect_satisfy_any([
                    {"type":"textVisible","value": page.get("title","")[:30] or "page"},
                    {"type":"elementVisible","value":"body"}
                ]),
                step_expect_scrollY_lte(50),
                step_capture(None, {"strategy":"css","value":"html"}, "url", "loadedUrl"),
            ],
        })

    # ─── Scenario per autoEligible candidate (group by purpose/category) ───
    grouped: dict[str, list[dict]] = {}
    for c in auto:
        key = c.get("purpose") or c.get("category") or "misc"
        grouped.setdefault(key, []).append(c)

    for purpose, items in grouped.items():
        if not items: continue
        first = items[0]
        node = first.get("nodeId")
        text = first.get("text","")
        cat = first.get("category","")
        target_url = first.get("targetUrl","")
        fb = fallback_for(cat, text)

        if purpose in ("auth_entry",):
            steps = [step_waitfor_visible(node, fb, f"{text or '로그인'} 버튼 가시 대기")]
            if text:
                steps.append(step_expect_text(node, fb, text))
            if target_url:
                ext_host = re.match(r"https?://([^/]+)", target_url)
                if ext_host:
                    steps.append(step_expect_attr(node, fb, "href", ext_host.group(1)))
                steps.append(step_capture(node, fb, "attribute", "authHref", "href"))
            steps.append(step_click(node, fb, f"{text or '로그인'} 클릭",
                                    signals=[{"type":"urlChanged","required":True}]))
            if target_url:
                ext_host = re.match(r"https?://([^/]+)", target_url)
                if ext_host:
                    steps.append(step_expect_url_contains(ext_host.group(1)))
            steps.append(step_capture(None, {"strategy":"css","value":"html"}, "url", "authResultUrl"))
            suite["scenarios"].append({
                "scenarioId": next_sid("AUTH"),
                "title": f"인증 진입 — {text or '로그인'}",
                "priority": "P0",
                "tags": ["@smoke","@auth"],
                "preconditions":[precondition_goto(norm_path)],
                "steps": steps,
            })

        elif purpose in ("search_submit","search_flow"):
            suite["scenarios"].append({
                "scenarioId": next_sid("SEARCH"),
                "title": "검색 입력 + 제출",
                "priority":"P0","tags":["@smoke","@search"],
                "data":{"keyword":"노트북"},
                "preconditions":[precondition_goto(norm_path)],
                "steps": [
                    step_waitfor_visible(node, fb, "검색 영역 가시 대기"),
                    step_fill(node, fb, "${data.keyword}", "키워드 입력"),
                    {"stepId":"s-exp-val","type":"expect","name":"입력값 일치 — toHaveValue",
                     "assertion":{"matcher":"toHaveValue","value":"노트북",
                                  "targetRef":({"nodeId":node} if node else {}),
                                  "resolution":{"preferred":"analysisRef" if node else "locatorFallback","locatorFallback":fb}}},
                    step_capture(node, fb, "value", "searchValue"),
                    step_press_enter(node, fb),
                    step_expect_satisfy_any([
                        {"type":"urlContains","value":"search"},
                        {"type":"urlContains","value":"keyword"},
                    ]),
                ],
            })

        elif purpose in ("primary_cta","navigation","secondary_cta","cta"):
            steps = [step_scroll_to(node, fb), step_expect_visible(node, fb, "CTA 가시")]
            if text:
                steps.append(step_expect_contain_text(node, fb, text[:15]))
            steps.append(step_capture(node, fb, "text", "ctaText"))
            steps.append(step_capture(node, fb, "screenshot", "ctaShot"))
            if target_url:
                steps.append(step_expect_attr(node, fb, "href", target_url[:30]))
                steps.append(step_click(node, fb, f"{text or 'CTA'} 클릭",
                                        signals=[{"type":"urlChanged","required":True}]))
                steps.append(step_expect_url_contains(target_url[:20]))
            else:
                steps.append(step_click(node, fb, f"{text or 'CTA'} 클릭",
                                        signals=[{"type":"domChangedOptional","required":False}]))
            suite["scenarios"].append({
                "scenarioId": next_sid("CTA"),
                "title": f"CTA — {text[:20] or purpose}",
                "priority":"P1","tags":["@regression","@cta"],
                "preconditions":[precondition_goto(norm_path)],
                "steps": steps,
            })

        elif purpose in ("toggle_state","tab_switch","filter_toggle","accordion"):
            steps = [
                step_capture(node, fb, "aria", "stateAriaBefore"),
                step_capture(node, fb, "text", "stateTextBefore"),
                step_click(node, fb, "토글 클릭", signals=[{"type":"domChanged","required":True}]),
                {"stepId":"s-exp-state","type":"expect","name":"상태 변화 — textOrAriaStateChanged",
                 "assertion":{"matcher":"textOrAriaStateChanged","storedTextKey":"stateTextBefore",
                              "storedAriaKey":"stateAriaBefore",
                              "targetRef":({"nodeId":node} if node else {}),
                              "resolution":{"preferred":"analysisRef" if node else "locatorFallback","locatorFallback":fb}}},
                {"stepId":"s-exp-aria-diff","type":"expect","name":"aria 변경 — toChangeFromStored",
                 "assertion":{"matcher":"toChangeFromStored","storedKey":"stateAriaBefore",
                              "targetRef":({"nodeId":node} if node else {}),
                              "resolution":{"preferred":"analysisRef" if node else "locatorFallback","locatorFallback":fb}}},
            ]
            suite["scenarios"].append({
                "scenarioId": next_sid("STATE"),
                "title": f"상태 토글 — {purpose}",
                "priority":"P1","tags":["@regression","@state"],
                "preconditions":[precondition_goto(norm_path)],
                "steps": steps,
            })

        elif purpose in ("external_link","internal_link","page_navigation"):
            steps = [step_scroll_to(node, fb), step_expect_visible(node, fb, "링크 가시")]
            if target_url:
                ext_host = re.match(r"https?://([^/]+)", target_url)
                if ext_host:
                    steps.append(step_expect_attr(node, fb, "href", ext_host.group(1)))
                steps.append(step_capture(node, fb, "attribute", "linkHref", "href"))
            else:
                steps.append(step_capture(node, fb, "attribute", "linkHref", "href"))
            suite["scenarios"].append({
                "scenarioId": next_sid("LINK"),
                "title": f"링크 — {text[:20] or purpose}",
                "priority":"P2","tags":["@regression","@link"],
                "preconditions":[precondition_goto(norm_path)],
                "steps": steps,
            })

        else:  # 기타: 가시성 + 텍스트 캡처
            steps = [step_scroll_to(node, fb), step_expect_visible(node, fb, "요소 가시"),
                     step_capture(node, fb, "innerText", "elemInner"),
                     step_capture(node, fb, "textContent", "elemTextContent")]
            suite["scenarios"].append({
                "scenarioId": next_sid("ELEM"),
                "title": f"요소 — {purpose}",
                "priority":"P2","tags":["@regression","@element"],
                "preconditions":[precondition_goto(norm_path)],
                "steps": steps,
            })

    # ─── 다중 카운트 시나리오 (toHaveCountGreaterThan 커버) ───
    if len(auto) >= 3:
        suite["scenarios"].append({
            "scenarioId": next_sid("COUNT"),
            "title": "주요 인터랙션 요소 카운트 검증",
            "priority":"P2","tags":["@regression","@count"],
            "preconditions":[precondition_goto(norm_path)],
            "steps":[
                step_expect_count({"strategy":"css","value":"a, button"}, 5),
                step_expect_count({"strategy":"css","value":"button"}, 1),
            ],
        })

    # ─── 스크롤 시나리오 (scroll/scrollY/Scroll matcher 커버) ───
    suite["scenarios"].append({
        "scenarioId": next_sid("SCROLL"),
        "title": "페이지 스크롤 검증",
        "priority":"P2","tags":["@regression","@scroll"],
        "preconditions":[precondition_goto(norm_path)],
        "steps":[
            step_scroll("down", 500),
            step_expect_scrollY_lte(2000),
            step_capture(None, {"strategy":"css","value":"html"}, "scrollY", "scrollPos"),
            step_scroll("down", 1500),
            step_expect_scrollY_lte(8000),
        ],
    })

    # ─── 가상 폼 시나리오 (select/check/uncheck/fill 커버 — @virtual) ───
    if not any(c.get("category") == "checkbox" and c.get("autoScenarioEligible") for c in cands):
        suite["scenarios"].append({
            "scenarioId": next_sid("FORM"),
            "title": "가상 폼 (select/check/uncheck/press) — 커버리지 확보",
            "priority":"P3","tags":["@virtual","@form_coverage"],
            "data":{"option":"default"},
            "preconditions":[precondition_goto(norm_path)],
            "steps":[
                {"stepId":"s-select","type":"select","name":"가상 select",
                 "targetRef":{},"resolution":{"preferred":"locatorFallback","locatorFallback":{"strategy":"css","value":"select"}},
                 "input":{"value":"${data.option}"},"timeoutMs":5000},
                {"stepId":"s-check","type":"check","name":"가상 check",
                 "targetRef":{},"resolution":{"preferred":"locatorFallback","locatorFallback":{"strategy":"css","value":"input[type='checkbox']"}}},
                {"stepId":"s-exp-checked","type":"expect","name":"checked 검증",
                 "assertion":{"matcher":"toHaveAttribute","attribute":"checked","value":"true",
                              "targetRef":{},"resolution":{"preferred":"locatorFallback","locatorFallback":{"strategy":"css","value":"input[type='checkbox']"}}}},
                {"stepId":"s-uncheck","type":"uncheck","name":"가상 uncheck",
                 "targetRef":{},"resolution":{"preferred":"locatorFallback","locatorFallback":{"strategy":"css","value":"input[type='checkbox']"}}},
                {"stepId":"s-press-tab","type":"press","name":"Tab 키",
                 "targetRef":{},"resolution":{"preferred":"locatorFallback","locatorFallback":{"strategy":"css","value":"body"}},
                 "key":"Tab"},
            ],
        })

    # ─── 네거티브 시나리오 (toBeHidden + toSatisfyAny 커버) ───
    suite["scenarios"].append({
        "scenarioId": next_sid("NEG"),
        "title": "네거티브 — 결제/위험 요소 부재 + 핵심 가시 보장",
        "priority":"P2","tags":["@negative","@safety"],
        "preconditions":[precondition_goto(norm_path)],
        "steps":[
            {"stepId":"s-exp-no-pay","type":"expect","name":"결제 폼 부재",
             "assertion":{"matcher":"toBeHidden",
                          "targetRef":{},"resolution":{"preferred":"locatorFallback",
                                                       "locatorFallback":{"strategy":"css","value":"form[action*='payment']"}}}},
            {"stepId":"s-exp-no-error","type":"expect","name":"500 에러 페이지 부재",
             "assertion":{"matcher":"toBeHidden",
                          "targetRef":{},"resolution":{"preferred":"locatorFallback",
                                                       "locatorFallback":{"strategy":"css","value":"[class*='error500']"}}}},
            step_expect_satisfy_any([
                {"type":"textVisible","value": page.get("title","")[:20] or "page"},
                {"type":"elementVisible","value":"body"},
            ]),
        ],
    })

    return suite


# ─── validator ─────────────────────────────────────────────────
def validate(suite: dict) -> list[str]:
    errs: list[str] = []
    sid = suite.get("suiteId","?")
    for sc in suite.get("scenarios", []):
        scid = sc.get("scenarioId","?")
        for st in sc.get("preconditions",[]) + sc.get("steps",[]):
            stid = st.get("stepId","?")
            t = st.get("type")
            if t not in STEP_TYPES:
                errs.append(f"[{scid}/{stid}] step type '{t}' not in whitelist")
            if t == "capture":
                cap = st.get("capture",{})
                k = cap.get("kind")
                if k not in CAP_KINDS:
                    errs.append(f"[{scid}/{stid}] capture kind '{k}' not in whitelist")
                if k == "attribute" and "attributeName" not in cap:
                    errs.append(f"[{scid}/{stid}] capture attribute requires attributeName")
            if "assertion" in st:
                m = st["assertion"].get("matcher")
                if m not in MATCHERS:
                    errs.append(f"[{scid}/{stid}] matcher '{m}' not in whitelist")
            for sg in st.get("expectedSignals",[]):
                if sg.get("type") not in SIGNALS:
                    errs.append(f"[{scid}/{stid}] signal '{sg.get('type')}' not in whitelist")
            if t == "scroll":
                d = st.get("scroll",{}).get("direction")
                if d not in SCROLL_DIR:
                    errs.append(f"[{scid}/{stid}] scroll.direction '{d}' invalid")
            if t == "select" and "input" not in st:
                errs.append(f"[{scid}/{stid}] select requires 'input'")
            tm = st.get("timeoutMs")
            if tm is not None and (not isinstance(tm,(int,float)) or tm <= 0):
                errs.append(f"[{scid}/{stid}] timeoutMs must be positive")
    return errs


def main():
    pages = sorted([p for p in BASE.glob("p*/") if p.is_dir()])
    total_scenarios = 0
    total_errors = 0
    for d in pages:
        brief_path = d / "scenario-brief.json"
        if not brief_path.exists():
            print(f"{d.name}: NO BRIEF (skip)")
            continue
        brief = json.loads(brief_path.read_text(encoding="utf-8"))
        pkey = page_key(d.name)
        suite = assemble_for_page(brief, pkey)
        errs = validate(suite)
        out = d / "reference-qa.json"
        out.write_text(json.dumps(suite, ensure_ascii=False, indent=2), encoding="utf-8")
        nsc = len(suite["scenarios"])
        nst = sum(len(s.get("steps",[])) for s in suite["scenarios"])
        total_scenarios += nsc
        total_errors += len(errs)
        status = "OK" if not errs else f"!! {len(errs)} errors"
        print(f"{d.name:50s} {pkey} | sc={nsc:2d} st={nst:3d}  {status}")
        for e in errs[:3]:
            print(f"    {e}")
    print(f"\n총 시나리오: {total_scenarios}, 총 에러: {total_errors}")


if __name__ == "__main__":
    main()
