"""Build coupangeats QA scenarios. Site has only 8 eligible nodes across 2 pages — limited but high-quality."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "coupangeats"

ANALYSIS_CONTEXT = {"analysisJobId": "coupangeats-2026", "siteName": "쿠팡이츠", "rootHost": "www.coupangeats.com",
    "pageGroups": [{"group": "about", "count": 1}, {"group": "home", "count": 1}]}
ENVIRONMENT = {"baseURL": "https://www.coupangeats.com", "locale": "ko-KR", "viewport": {"width": 1920, "height": 1080}}
DEFAULTS = {"executionPolicy": {"stopOnFailure": False, "maxStepRetries": 1, "timeoutMs": 15000, "expectTimeoutMs": 5000, "captureOnFailure": True, "captureOnSuccess": False},
    "safety": {"allowExternalNavigation": True, "allowFileUpload": False, "allowDestructiveAction": False, "allowSensitiveAuthAction": False}}
RES = {"preferred": "analysisRef", "strict": False}

HOME = "p001_www_coupangeats_com_"
ABOUT = "p002_www_coupangeats_com_about"


def n(p, node): return f"{p}:node-{node}"
def goto(url, sid="pre-1"): return {"stepId": sid, "type": "goto", "url": url, "timeoutMs": 15000, "name": "goto step"}
def waitFor(sid, t): return {"stepId": sid, "type": "waitFor", "targetRef": {"nodeId": t}, "waitFor": {"kind": "visible"}, "timeoutMs": 4000, "resolution": RES, "name": "waitFor step"}
def expect_visible(sid, t): return {"stepId": sid, "type": "expect", "assertion": {"matcher": "toBeVisible", "targetRef": {"nodeId": t}}, "timeoutMs": 5000, "name": "expect step"}
def expect_text(sid, t, v): return {"stepId": sid, "type": "expect", "assertion": {"matcher": "toContainText", "targetRef": {"nodeId": t}, "value": v}, "timeoutMs": 5000, "name": "expect step"}
def expect_url(sid, v): return {"stepId": sid, "type": "expect", "assertion": {"matcher": "toContainURL", "value": v}, "timeoutMs": 5000, "name": "expect step"}
def expect_attr(sid, t, a, v): return {"stepId": sid, "type": "expect", "assertion": {"matcher": "toHaveAttribute", "targetRef": {"nodeId": t}, "attributeName": a, "value": v}, "timeoutMs": 5000, "name": "expect step"}
def click(sid, t, signal="urlChanged", required=True): return {"stepId": sid, "type": "click", "targetRef": {"nodeId": t}, "expectedSignals": [{"type": signal, "required": required}], "timeoutMs": 5000, "resolution": RES, "name": "click step"}
def scroll_to(sid, t): return {"stepId": sid, "type": "scrollToElement", "targetRef": {"nodeId": t}, "timeoutMs": 5000, "resolution": RES, "name": "scrollToElement step"}
def capture_text(sid, t, k): return {"stepId": sid, "type": "capture", "targetRef": {"nodeId": t}, "capture": {"kind": "text", "saveAs": k}, "timeoutMs": 5000, "resolution": RES, "name": "capture step"}
def capture_screenshot(sid, t, k): return {"stepId": sid, "type": "capture", "targetRef": {"nodeId": t}, "capture": {"kind": "screenshot", "saveAs": k}, "timeoutMs": 5000, "resolution": RES, "name": "capture step"}
def press(sid, t, key): return {"stepId": sid, "type": "press", "targetRef": {"nodeId": t}, "key": key, "timeoutMs": 5000, "resolution": RES, "name": "press step"}
def add(p, sc): p.append(sc)
def build_suite(scs, sid, title, desc, reasoning):
    return {"suiteId": sid, "title": title, "description": desc, "analysisContext": ANALYSIS_CONTEXT, "environment": ENVIRONMENT, "defaults": DEFAULTS, "scenarios": scs, "reasoning": reasoning}
def write_part(fn, suite):
    out = DATA / fn
    out.write_text(json.dumps(suite, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"wrote {out} | scenarios={len(suite['scenarios'])}")


# ========== PART 1 (001-018): smoke + regression + e2e ==========
PART1 = []

add(PART1, {"scenarioId": "COUPANGEATS-SMOKE-001", "title": "Home / 앱 다운로드 CTA 노출",
    "description": "Home 의 앱 다운로드 CTA(35) 가시 + 라벨 일치 검증 — 모바일 앱 acquisition 핵심 동선.",
    "category": "smoke", "priority": "P0", "tags": ["@smoke", "@home", "@app_install"], "data": {},
    "preconditions": [goto("/")],
    "steps": [waitFor("s1", n(HOME, "35")), expect_visible("s2", n(HOME, "35")), expect_text("s3", n(HOME, "35"), "앱 다운로드")],
    "reasoning": "쿠팡이츠 smoke. 모바일 앱 다운로드는 매출 acquisition 의 핵심이라 CTA 가시성 + 라벨 P0 검증."})

add(PART1, {"scenarioId": "COUPANGEATS-SMOKE-002", "title": "Home / 배달파트너 신청 진입점 노출",
    "description": "Home 배달파트너 신청(12) 가시 + 라벨 검증.",
    "category": "smoke", "priority": "P1", "tags": ["@smoke", "@home", "@partner"], "data": {},
    "preconditions": [goto("/")],
    "steps": [waitFor("s1", n(HOME, "12")), expect_visible("s2", n(HOME, "12")), expect_text("s3", n(HOME, "12"), "배달파트너 신청")],
    "reasoning": "쿠팡이츠 smoke. 배달 파트너 acquisition 진입점 노출 검증 (운영 라인)."})

add(PART1, {"scenarioId": "COUPANGEATS-SMOKE-003", "title": "Home / 사장님 입점 문의 진입점 노출",
    "description": "Home 사장님 입점 문의(14) 가시 + 라벨 검증.",
    "category": "smoke", "priority": "P1", "tags": ["@smoke", "@home", "@store_partner"], "data": {},
    "preconditions": [goto("/")],
    "steps": [waitFor("s1", n(HOME, "14")), expect_visible("s2", n(HOME, "14")), expect_text("s3", n(HOME, "14"), "사장님 입점 문의")],
    "reasoning": "쿠팡이츠 smoke. 가맹점 acquisition 진입점 노출 검증 (B2B 매출 라인)."})

add(PART1, {"scenarioId": "COUPANGEATS-SMOKE-004", "title": "Home / 브랜드 스토리 진입점 노출",
    "description": "Home 브랜드 스토리(16) 가시 + 라벨 검증.",
    "category": "smoke", "priority": "P2", "tags": ["@smoke", "@home", "@brand"], "data": {},
    "preconditions": [goto("/")],
    "steps": [waitFor("s1", n(HOME, "16")), expect_visible("s2", n(HOME, "16")), expect_text("s3", n(HOME, "16"), "브랜드 스토리")],
    "reasoning": "쿠팡이츠 smoke. 브랜드 스토리 진입점 노출 검증."})

add(PART1, {"scenarioId": "COUPANGEATS-SMOKE-005", "title": "About / 배달파트너·입점 문의 동시 노출",
    "description": "/about 의 배달파트너(12) + 사장님 입점 문의(14) 모두 가시 검증.",
    "category": "smoke", "priority": "P1", "tags": ["@smoke", "@about", "@partner_grid"], "data": {},
    "preconditions": [goto("/about")],
    "steps": [waitFor("s1", n(ABOUT, "12")), expect_visible("s2", n(ABOUT, "12")), expect_visible("s3", n(ABOUT, "14"))],
    "reasoning": "쿠팡이츠 smoke. about 페이지에서도 양 진입점이 일관 노출되는지 검증."})

add(PART1, {"scenarioId": "COUPANGEATS-REGR-006", "title": "Home / 배달파트너 href 호스트 검증",
    "description": "배달파트너 신청(12) href 가 ces.coupangeats.com 호스트를 포함하는지 검증.",
    "category": "regression", "priority": "P1", "tags": ["@regression", "@href", "@external"], "data": {},
    "preconditions": [goto("/")],
    "steps": [waitFor("s1", n(HOME, "12")), expect_attr("s2", n(HOME, "12"), "href", "ces.coupangeats.com")],
    "reasoning": "쿠팡이츠 regression. 배달파트너 진입의 외부 ces 호스트 attribute 회귀 검출."})

add(PART1, {"scenarioId": "COUPANGEATS-REGR-007", "title": "Home / 사장님 입점 href 호스트 검증",
    "description": "사장님 입점(14) href 가 store.coupangeats.com 호스트를 포함하는지 검증.",
    "category": "regression", "priority": "P1", "tags": ["@regression", "@href", "@external", "@store"], "data": {},
    "preconditions": [goto("/")],
    "steps": [waitFor("s1", n(HOME, "14")), expect_attr("s2", n(HOME, "14"), "href", "store.coupangeats.com")],
    "reasoning": "쿠팡이츠 regression. 가맹점 진입의 외부 store 호스트 attribute 회귀 검출."})

add(PART1, {"scenarioId": "COUPANGEATS-REGR-008", "title": "Home / 브랜드 스토리 href 검증",
    "description": "브랜드 스토리(16) href 가 /about 경로를 포함하는지 검증.",
    "category": "regression", "priority": "P2", "tags": ["@regression", "@href", "@about"], "data": {},
    "preconditions": [goto("/")],
    "steps": [waitFor("s1", n(HOME, "16")), expect_attr("s2", n(HOME, "16"), "href", "/about")],
    "reasoning": "쿠팡이츠 regression. 브랜드 스토리 진입 path attribute 검증."})

add(PART1, {"scenarioId": "COUPANGEATS-REGR-009", "title": "Home / 예스뎁 외부 partner href 검증",
    "description": "예스뎁(223) href 가 yesdev.kr 호스트를 포함하는지 검증.",
    "category": "regression", "priority": "P3", "tags": ["@regression", "@href", "@external"], "data": {},
    "preconditions": [goto("/")],
    "steps": [scroll_to("s1", n(HOME, "223")), expect_attr("s2", n(HOME, "223"), "href", "yesdev.kr")],
    "reasoning": "쿠팡이츠 regression. 외부 파트너 예스뎁 호스트 attribute 회귀 검출 (long-tail)."})

add(PART1, {"scenarioId": "COUPANGEATS-REGR-010", "title": "About / 배달파트너 href 검증",
    "description": "/about 의 배달파트너(12) href 가 ces.coupangeats.com 인지 검증.",
    "category": "regression", "priority": "P2", "tags": ["@regression", "@href", "@about"], "data": {},
    "preconditions": [goto("/about")],
    "steps": [waitFor("s1", n(ABOUT, "12")), expect_attr("s2", n(ABOUT, "12"), "href", "ces.coupangeats.com")],
    "reasoning": "쿠팡이츠 regression. about 페이지에서도 배달파트너 외부 호스트 attribute 일관 유지 검증."})

add(PART1, {"scenarioId": "COUPANGEATS-REGR-011", "title": "About / 사장님 입점 href 검증",
    "description": "/about 의 사장님 입점(14) href 가 store.coupangeats.com 인지 검증.",
    "category": "regression", "priority": "P2", "tags": ["@regression", "@href", "@about"], "data": {},
    "preconditions": [goto("/about")],
    "steps": [waitFor("s1", n(ABOUT, "14")), expect_attr("s2", n(ABOUT, "14"), "href", "store.coupangeats.com")],
    "reasoning": "쿠팡이츠 regression. about 페이지에서도 가맹점 외부 호스트 attribute 일관 유지 검증."})

add(PART1, {"scenarioId": "COUPANGEATS-REGR-012", "title": "About / 브랜드 스토리 self href 검증",
    "description": "/about 의 브랜드 스토리(16) href 가 /about/ 인지 검증.",
    "category": "regression", "priority": "P3", "tags": ["@regression", "@href"], "data": {},
    "preconditions": [goto("/about")],
    "steps": [waitFor("s1", n(ABOUT, "16")), expect_attr("s2", n(ABOUT, "16"), "href", "/about")],
    "reasoning": "쿠팡이츠 regression. about 페이지의 self-link href 검증."})

add(PART1, {"scenarioId": "COUPANGEATS-E2E-013", "title": "Home → 배달파트너 외부 진입 ces.coupangeats.com",
    "description": "배달파트너(12) 클릭 → ces.coupangeats.com 호스트로 이동 검증.",
    "category": "e2e", "priority": "P0", "tags": ["@e2e", "@partner", "@external"], "data": {},
    "preconditions": [goto("/")],
    "steps": [waitFor("s1", n(HOME, "12")), click("s2", n(HOME, "12")), expect_url("s3", "ces.coupangeats.com")],
    "reasoning": "쿠팡이츠 e2e. 배달 파트너 acquisition 의 외부 호스트 진입 P0 검증 — 운영 라인 핵심."})

add(PART1, {"scenarioId": "COUPANGEATS-E2E-014", "title": "Home → 사장님 입점 외부 진입 store.coupangeats.com",
    "description": "사장님 입점(14) 클릭 → store.coupangeats.com 호스트로 이동 검증.",
    "category": "e2e", "priority": "P0", "tags": ["@e2e", "@store", "@external"], "data": {},
    "preconditions": [goto("/")],
    "steps": [waitFor("s1", n(HOME, "14")), click("s2", n(HOME, "14")), expect_url("s3", "store.coupangeats.com")],
    "reasoning": "쿠팡이츠 e2e. 가맹점 acquisition 의 외부 호스트 진입 P0 검증 — B2B 매출 라인 핵심."})

add(PART1, {"scenarioId": "COUPANGEATS-E2E-015", "title": "Home → 브랜드 스토리 → /about cross-page",
    "description": "브랜드 스토리(16) 클릭 → /about 페이지로 이동 검증.",
    "category": "e2e", "priority": "P1", "tags": ["@e2e", "@about"], "data": {},
    "preconditions": [goto("/")],
    "steps": [waitFor("s1", n(HOME, "16")), click("s2", n(HOME, "16")), expect_url("s3", "/about")],
    "reasoning": "쿠팡이츠 e2e. 브랜드 스토리 진입의 cross-page 라우팅 검증."})

add(PART1, {"scenarioId": "COUPANGEATS-E2E-016", "title": "Home → 예스뎁 외부 진입 yesdev.kr",
    "description": "예스뎁(223) 클릭 → yesdev.kr 호스트로 이동 검증.",
    "category": "e2e", "priority": "P3", "tags": ["@e2e", "@external"], "data": {},
    "preconditions": [goto("/")],
    "steps": [scroll_to("s1", n(HOME, "223")), click("s2", n(HOME, "223")), expect_url("s3", "yesdev.kr")],
    "reasoning": "쿠팡이츠 e2e. 외부 파트너 yesdev.kr 진입 검증 (long-tail)."})

add(PART1, {"scenarioId": "COUPANGEATS-E2E-017", "title": "About → 배달파트너 외부 진입",
    "description": "/about 의 배달파트너(12) 클릭 → ces.coupangeats.com 으로 이동 검증.",
    "category": "e2e", "priority": "P1", "tags": ["@e2e", "@partner", "@about"], "data": {},
    "preconditions": [goto("/about")],
    "steps": [waitFor("s1", n(ABOUT, "12")), click("s2", n(ABOUT, "12")), expect_url("s3", "ces.coupangeats.com")],
    "reasoning": "쿠팡이츠 e2e. about 페이지에서도 배달파트너 진입이 일관 라우팅되는지 검증."})

add(PART1, {"scenarioId": "COUPANGEATS-E2E-018", "title": "About → 사장님 입점 외부 진입",
    "description": "/about 의 사장님 입점(14) 클릭 → store.coupangeats.com 으로 이동 검증.",
    "category": "e2e", "priority": "P1", "tags": ["@e2e", "@store", "@about"], "data": {},
    "preconditions": [goto("/about")],
    "steps": [waitFor("s1", n(ABOUT, "14")), click("s2", n(ABOUT, "14")), expect_url("s3", "store.coupangeats.com")],
    "reasoning": "쿠팡이츠 e2e. about 페이지에서도 가맹점 진입이 일관 라우팅되는지 검증."})

PART1_SUITE = build_suite(PART1, "COUPANGEATS-2026-001",
    "쿠팡이츠 QA Suite Part 1 (smoke + regression + e2e)",
    "쿠팡이츠 메인의 앱 다운로드, 배달파트너 acquisition (ces.coupangeats), 가맹점 acquisition (store.coupangeats), 브랜드 스토리 라우팅 검증.",
    "Built coupangeats suite. small landing/about site (8 eligible nodes). Behavior-based smoke + href attribute + cross-host external e2e.")


# ========== PART 2 (019-035): externalNavigation + capture + press_key + cross-page ==========
PART2 = []

add(PART2, {"scenarioId": "COUPANGEATS-EXTNAV-019", "title": "Home → 배달파트너 외부 ces 진입 (외부 검증)",
    "description": "배달파트너(12) 클릭 시 ces.coupangeats.com 호스트로 navigates 검증.",
    "category": "externalNavigation", "priority": "P0", "tags": ["@external", "@ces"], "data": {},
    "preconditions": [goto("/")],
    "steps": [waitFor("s1", n(HOME, "12")), click("s2", n(HOME, "12")), expect_url("s3", "ces.coupangeats.com")],
    "reasoning": "쿠팡이츠 externalNavigation. ces 자매 외부 호스트 진입 P0 검증."})

add(PART2, {"scenarioId": "COUPANGEATS-EXTNAV-020", "title": "Home → 사장님 store 외부 진입",
    "description": "사장님 입점(14) 클릭 시 store.coupangeats.com 호스트로 navigates 검증.",
    "category": "externalNavigation", "priority": "P0", "tags": ["@external", "@store"], "data": {},
    "preconditions": [goto("/")],
    "steps": [waitFor("s1", n(HOME, "14")), click("s2", n(HOME, "14")), expect_url("s3", "store.coupangeats.com")],
    "reasoning": "쿠팡이츠 externalNavigation. store 자매 외부 호스트 진입 P0 검증."})

add(PART2, {"scenarioId": "COUPANGEATS-EXTNAV-021", "title": "Home → yesdev.kr 외부 partner 진입",
    "description": "예스뎁(223) 클릭 시 yesdev.kr 호스트로 navigates 검증.",
    "category": "externalNavigation", "priority": "P3", "tags": ["@external", "@partner"], "data": {},
    "preconditions": [goto("/")],
    "steps": [scroll_to("s1", n(HOME, "223")), click("s2", n(HOME, "223")), expect_url("s3", "yesdev.kr")],
    "reasoning": "쿠팡이츠 externalNavigation. 외부 파트너 yesdev 진입 검증."})

add(PART2, {"scenarioId": "COUPANGEATS-EXTNAV-022", "title": "About → ces.coupangeats 외부 진입",
    "description": "/about 의 배달파트너(12) 클릭 시 ces 외부 진입 검증.",
    "category": "externalNavigation", "priority": "P1", "tags": ["@external", "@about"], "data": {},
    "preconditions": [goto("/about")],
    "steps": [waitFor("s1", n(ABOUT, "12")), click("s2", n(ABOUT, "12")), expect_url("s3", "ces.coupangeats.com")],
    "reasoning": "쿠팡이츠 externalNavigation. about 페이지에서 ces 외부 진입 일관성 검증."})

add(PART2, {"scenarioId": "COUPANGEATS-EXTNAV-023", "title": "About → store.coupangeats 외부 진입",
    "description": "/about 의 사장님 입점(14) 클릭 시 store 외부 진입 검증.",
    "category": "externalNavigation", "priority": "P1", "tags": ["@external", "@about"], "data": {},
    "preconditions": [goto("/about")],
    "steps": [waitFor("s1", n(ABOUT, "14")), click("s2", n(ABOUT, "14")), expect_url("s3", "store.coupangeats.com")],
    "reasoning": "쿠팡이츠 externalNavigation. about 페이지에서 store 외부 진입 일관성 검증."})

add(PART2, {"scenarioId": "COUPANGEATS-CAPTU-024", "title": "Home / 앱 다운로드 CTA visual artifact",
    "description": "Home 앱 다운로드(35) 스크린샷 artifact + 라벨 일치 검증.",
    "category": "capture_compare", "priority": "P1", "tags": ["@capture", "@app_install"], "data": {},
    "preconditions": [goto("/")],
    "steps": [waitFor("s1", n(HOME, "35")), capture_screenshot("s2", n(HOME, "35"), "appDownloadCtaArtifact"),
              expect_text("s3", n(HOME, "35"), "앱 다운로드")],
    "reasoning": "쿠팡이츠 capture_compare. acquisition CTA 디자인 + 라벨 회귀 비교 artifact."})

add(PART2, {"scenarioId": "COUPANGEATS-CAPTU-025", "title": "Home → About / 배달파트너 라벨 cross-page 일관성",
    "description": "Home 배달파트너(12) 라벨 capture 후 /about 의 배달파트너(12) 동일 라벨 일치 확인.",
    "category": "capture_compare", "priority": "P1", "tags": ["@capture", "@cross_page"], "data": {},
    "preconditions": [goto("/")],
    "steps": [waitFor("s1", n(HOME, "12")), capture_text("s2", n(HOME, "12"), "homePartnerLabel"),
              expect_text("s3", n(HOME, "12"), "배달파트너 신청"),
              goto("/about", "s4"), waitFor("s5", n(ABOUT, "12")),
              expect_text("s6", n(ABOUT, "12"), "배달파트너 신청")],
    "reasoning": "쿠팡이츠 capture_compare. 배달파트너 라벨 cross-page 일관성 검증."})

add(PART2, {"scenarioId": "COUPANGEATS-CAPTU-026", "title": "Home → About / 사장님 입점 라벨 cross-page",
    "description": "Home 사장님 입점(14) 라벨 capture 후 /about 동일 라벨 확인.",
    "category": "capture_compare", "priority": "P1", "tags": ["@capture", "@cross_page"], "data": {},
    "preconditions": [goto("/")],
    "steps": [waitFor("s1", n(HOME, "14")), capture_text("s2", n(HOME, "14"), "homeStoreLabel"),
              expect_text("s3", n(HOME, "14"), "사장님 입점 문의"),
              goto("/about", "s4"), waitFor("s5", n(ABOUT, "14")),
              expect_text("s6", n(ABOUT, "14"), "사장님 입점 문의")],
    "reasoning": "쿠팡이츠 capture_compare. 가맹점 진입 라벨 cross-page 일관성 검증."})

add(PART2, {"scenarioId": "COUPANGEATS-CAPTU-027", "title": "Home / 브랜드 스토리 라벨 capture",
    "description": "브랜드 스토리(16) 라벨 capture + 정확성 확인.",
    "category": "capture_compare", "priority": "P2", "tags": ["@capture", "@brand"], "data": {},
    "preconditions": [goto("/")],
    "steps": [waitFor("s1", n(HOME, "16")), capture_text("s2", n(HOME, "16"), "brandStoryLabel"),
              expect_text("s3", n(HOME, "16"), "브랜드 스토리")],
    "reasoning": "쿠팡이츠 capture_compare. 브랜드 진입 라벨 capture + 일치 검증."})

add(PART2, {"scenarioId": "COUPANGEATS-PRESS-028", "title": "Home / 배달파트너 Enter 키 → ces 외부 진입",
    "description": "배달파트너(12) 포커스 후 Enter 키 → ces.coupangeats.com 으로 navigates 검증.",
    "category": "press_key", "priority": "P1", "tags": ["@keyboard", "@partner"], "data": {},
    "preconditions": [goto("/")],
    "steps": [waitFor("s1", n(HOME, "12")), press("s2", n(HOME, "12"), "Enter"), expect_url("s3", "ces.coupangeats.com")],
    "reasoning": "쿠팡이츠 press_key. 키보드로 외부 진입의 outcome 검증."})

add(PART2, {"scenarioId": "COUPANGEATS-PRESS-029", "title": "Home / 사장님 Enter 키 → store 외부",
    "description": "사장님 입점(14) Enter 키 → store.coupangeats.com 진입 검증.",
    "category": "press_key", "priority": "P1", "tags": ["@keyboard", "@store"], "data": {},
    "preconditions": [goto("/")],
    "steps": [waitFor("s1", n(HOME, "14")), press("s2", n(HOME, "14"), "Enter"), expect_url("s3", "store.coupangeats.com")],
    "reasoning": "쿠팡이츠 press_key. 가맹점 진입의 키보드 outcome 검증."})

add(PART2, {"scenarioId": "COUPANGEATS-PRESS-030", "title": "Home / 브랜드 스토리 Enter 키 → /about",
    "description": "브랜드 스토리(16) Enter 키 → /about 진입 검증.",
    "category": "press_key", "priority": "P2", "tags": ["@keyboard", "@about"], "data": {},
    "preconditions": [goto("/")],
    "steps": [waitFor("s1", n(HOME, "16")), press("s2", n(HOME, "16"), "Enter"), expect_url("s3", "/about")],
    "reasoning": "쿠팡이츠 press_key. 브랜드 스토리 키보드 outcome 검증."})

add(PART2, {"scenarioId": "COUPANGEATS-PRESS-031", "title": "About / 배달파트너 Enter 키",
    "description": "/about 배달파트너(12) Enter 키 → ces 외부 진입 검증.",
    "category": "press_key", "priority": "P2", "tags": ["@keyboard", "@about"], "data": {},
    "preconditions": [goto("/about")],
    "steps": [waitFor("s1", n(ABOUT, "12")), press("s2", n(ABOUT, "12"), "Enter"), expect_url("s3", "ces.coupangeats.com")],
    "reasoning": "쿠팡이츠 press_key. about 페이지에서 키보드 외부 진입 일관성."})

add(PART2, {"scenarioId": "COUPANGEATS-PRESS-032", "title": "About / 사장님 Enter 키",
    "description": "/about 사장님(14) Enter 키 → store 외부 진입 검증.",
    "category": "press_key", "priority": "P2", "tags": ["@keyboard", "@about"], "data": {},
    "preconditions": [goto("/about")],
    "steps": [waitFor("s1", n(ABOUT, "14")), press("s2", n(ABOUT, "14"), "Enter"), expect_url("s3", "store.coupangeats.com")],
    "reasoning": "쿠팡이츠 press_key. about 페이지에서 가맹점 키보드 outcome 검증."})

add(PART2, {"scenarioId": "COUPANGEATS-REGR-033", "title": "Home / 5종 진입점 동시 노출",
    "description": "Home 의 5종 진입점 — 앱 다운로드(35), 배달파트너(12), 사장님 입점(14), 브랜드 스토리(16), 예스뎁(223) — 모두 가시 검증.",
    "category": "regression", "priority": "P1", "tags": ["@regression", "@home_grid"], "data": {},
    "preconditions": [goto("/")],
    "steps": [scroll_to("s1", n(HOME, "35")), expect_visible("s2", n(HOME, "35")),
              expect_visible("s3", n(HOME, "12")), expect_visible("s4", n(HOME, "14")),
              expect_visible("s5", n(HOME, "16")), expect_visible("s6", n(HOME, "223"))],
    "reasoning": "쿠팡이츠 regression. Home 의 모든 진입점 5종이 어느 하나라도 누락되면 acquisition 동선 일부 차단되므로 그리드 회귀 검출."})

add(PART2, {"scenarioId": "COUPANGEATS-REGR-034", "title": "About / 3종 진입점 동시 노출",
    "description": "/about 의 진입점 3종 — 배달파트너(12), 사장님(14), 브랜드 스토리(16) — 모두 가시 검증.",
    "category": "regression", "priority": "P2", "tags": ["@regression", "@about_grid"], "data": {},
    "preconditions": [goto("/about")],
    "steps": [waitFor("s1", n(ABOUT, "12")), expect_visible("s2", n(ABOUT, "12")),
              expect_visible("s3", n(ABOUT, "14")), expect_visible("s4", n(ABOUT, "16"))],
    "reasoning": "쿠팡이츠 regression. about 페이지의 진입점 3종 그리드 회귀 검출."})

add(PART2, {"scenarioId": "COUPANGEATS-CAPTU-035", "title": "Home / 5종 진입점 visual artifact",
    "description": "Home 의 진입점 그리드 영역(35) 스크린샷 artifact 생성.",
    "category": "capture_compare", "priority": "P2", "tags": ["@capture", "@screenshot", "@home"], "data": {},
    "preconditions": [goto("/")],
    "steps": [waitFor("s1", n(HOME, "35")), capture_screenshot("s2", n(HOME, "35"), "homeEntriesArtifact"),
              expect_visible("s3", n(HOME, "35"))],
    "reasoning": "쿠팡이츠 capture_compare. Home 진입점 그리드의 visual regression artifact."})

PART2_SUITE = build_suite(PART2, "COUPANGEATS-2026-002",
    "쿠팡이츠 QA Suite Part 2 (external + capture + keyboard + grid)",
    "ces/store/yesdev.kr 외부 호스트 진입, 라벨 cross-page 일관성, 키보드 활성화 outcome, 진입점 그리드 회귀 검증.",
    "Built coupangeats suite. external host verification, capture-based label consistency, keyboard outcome, grid regression for the small site.")


if __name__ == "__main__":
    write_part("coupangeats_scenarios_part1_001_018.json", PART1_SUITE)
    write_part("coupangeats_scenarios_part2_019_035.json", PART2_SUITE)
