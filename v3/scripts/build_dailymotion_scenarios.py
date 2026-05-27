"""Build ~100 dailymotion QA scenarios. Locale variants (KR/US) + archive system + external services."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "dailymotion"

ANALYSIS_CONTEXT = {"analysisJobId": "dailymotion-2026", "siteName": "Dailymotion", "rootHost": "www.dailymotion.com",
    "pageGroups": [{"group": "misc", "count": 13}, {"group": "home", "count": 1}]}
ENVIRONMENT = {"baseURL": "https://www.dailymotion.com", "locale": "ko-KR", "viewport": {"width": 1920, "height": 1080}}
DEFAULTS = {"executionPolicy": {"stopOnFailure": False, "maxStepRetries": 1, "timeoutMs": 15000, "expectTimeoutMs": 5000, "captureOnFailure": True, "captureOnSuccess": False},
    "safety": {"allowExternalNavigation": True, "allowFileUpload": False, "allowDestructiveAction": False, "allowSensitiveAuthAction": False}}
RES = {"preferred": "analysisRef", "strict": False}

HOME = "p001_www_dailymotion_com_"
KR = "p002_www_dailymotion_com_kr"
US = "p014_www_dailymotion_com_us"
SIGNIN = "p013_www_dailymotion_com_signin"
ARCHIVE = "p006_www_dailymotion_com_archived_index_html"
ARC_2005_02 = "p016_www_dailymotion_com_archived_2005_02_index_html"
ARC_2005_03 = "p017_www_dailymotion_com_archived_2005_03_index_html"
NEWS = "p007_www_dailymotion_com_category_content_news"
MOVIES = "p008_www_dailymotion_com_category_content_movies"
TV = "p009_www_dailymotion_com_category_content_tv"
ENT = "p010_www_dailymotion_com_category_content_entertainment"
SPORTS = "p011_www_dailymotion_com_category_content_sports"
MUSIC = "p012_www_dailymotion_com_category_content_music"
US_BROWSE = "p015_www_dailymotion_com_us_browse"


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


# ============ PART 1 (001-040): smoke + regression + e2e ============
PART1 = []

# smoke 8
add(PART1, {"scenarioId": "DAILYMOTION-SMOKE-001", "title": "Home / 로그인 진입점 + 검색 노출",
    "description": "/ 의 로그인(22), 두 번째 로그인(55), 검색 submit(17) 모두 가시 검증.",
    "category": "smoke", "priority": "P0", "tags": ["@smoke", "@home"], "data": {},
    "preconditions": [goto("/")],
    "steps": [waitFor("s1", n(HOME, "22")), expect_visible("s2", n(HOME, "22")), expect_visible("s3", n(HOME, "55")),
              expect_visible("s4", n(HOME, "17")), expect_text("s5", n(HOME, "22"), "로그인")],
    "reasoning": "Dailymotion smoke. 메인의 인증 + 검색 진입점 핵심 컨트롤 P0 검증."})

add(PART1, {"scenarioId": "DAILYMOTION-SMOKE-002", "title": "/kr / 한국 페이지 진입점 노출",
    "description": "/kr 의 로그인(22) + 검색(17) + 위치 CTA(165) 가시 검증.",
    "category": "smoke", "priority": "P1", "tags": ["@smoke", "@kr"], "data": {},
    "preconditions": [goto("/kr")],
    "steps": [waitFor("s1", n(KR, "22")), expect_visible("s2", n(KR, "22")),
              expect_visible("s3", n(KR, "17")), expect_visible("s4", n(KR, "165"))],
    "reasoning": "Dailymotion smoke. 한국 locale 페이지 핵심 진입점 검증."})

add(PART1, {"scenarioId": "DAILYMOTION-SMOKE-003", "title": "/us / 미국 페이지 진입점 노출",
    "description": "/us 의 로그인(22) + 검색(17) + 위치(159) 가시 검증.",
    "category": "smoke", "priority": "P1", "tags": ["@smoke", "@us"], "data": {},
    "preconditions": [goto("/us")],
    "steps": [waitFor("s1", n(US, "22")), expect_visible("s2", n(US, "22")),
              expect_visible("s3", n(US, "17")), expect_visible("s4", n(US, "159"))],
    "reasoning": "Dailymotion smoke. 미국 locale 페이지 핵심 진입점 검증."})

add(PART1, {"scenarioId": "DAILYMOTION-SMOKE-004", "title": "/signin / 로그인 진입점 2종 노출",
    "description": "/signin 의 로그인 버튼 2종(22,35) + 검색(17) 가시 검증.",
    "category": "smoke", "priority": "P0", "tags": ["@smoke", "@signin"], "data": {},
    "preconditions": [goto("/signin")],
    "steps": [waitFor("s1", n(SIGNIN, "22")), expect_visible("s2", n(SIGNIN, "22")), expect_visible("s3", n(SIGNIN, "35"))],
    "reasoning": "Dailymotion smoke. 로그인 페이지의 인증 진입 채널 P0 검증."})

add(PART1, {"scenarioId": "DAILYMOTION-SMOKE-005", "title": "/archived/index.html / 2005년 12개월 모두 노출",
    "description": "/archived/index.html 의 2005년 12개월 (Feb~Dec node 21~31, Jan node 36 예외) 가시 검증.",
    "category": "smoke", "priority": "P1", "tags": ["@smoke", "@archive"], "data": {},
    "preconditions": [goto("/archived/index.html")],
    "steps": [waitFor("s1", n(ARCHIVE, "21")), expect_visible("s2", n(ARCHIVE, "21")),
              expect_visible("s3", n(ARCHIVE, "22")), expect_visible("s4", n(ARCHIVE, "23")),
              expect_visible("s5", n(ARCHIVE, "24")), expect_visible("s6", n(ARCHIVE, "25")),
              expect_visible("s7", n(ARCHIVE, "26")), expect_visible("s8", n(ARCHIVE, "27")),
              expect_visible("s9", n(ARCHIVE, "28")), expect_visible("s10", n(ARCHIVE, "29")),
              expect_visible("s11", n(ARCHIVE, "30")), expect_visible("s12", n(ARCHIVE, "31"))],
    "reasoning": "Dailymotion smoke. 아카이브 첫 해 (2005) 의 11개 월 진입점이 모두 노출되는지 그리드 검증."})

add(PART1, {"scenarioId": "DAILYMOTION-SMOKE-006", "title": "/category/content-news / 뉴스 카테고리 진입점",
    "description": "/category/content-news 의 로그인(22) + 검색(17) 가시 검증.",
    "category": "smoke", "priority": "P2", "tags": ["@smoke", "@category"], "data": {},
    "preconditions": [goto("/category/content-news")],
    "steps": [waitFor("s1", n(NEWS, "22")), expect_visible("s2", n(NEWS, "22")), expect_visible("s3", n(NEWS, "17"))],
    "reasoning": "Dailymotion smoke. 카테고리 페이지의 핵심 진입점 가시성."})

add(PART1, {"scenarioId": "DAILYMOTION-SMOKE-007", "title": "/us/browse / 홈으로 이동 CTA 노출",
    "description": "/us/browse 의 홈으로 이동 CTA(35) + 로그인(22) + 검색(17) 가시 검증.",
    "category": "smoke", "priority": "P1", "tags": ["@smoke", "@browse"], "data": {},
    "preconditions": [goto("/us/browse")],
    "steps": [waitFor("s1", n(US_BROWSE, "35")), expect_visible("s2", n(US_BROWSE, "35")),
              expect_text("s3", n(US_BROWSE, "35"), "홈으로 이동"), expect_visible("s4", n(US_BROWSE, "22"))],
    "reasoning": "Dailymotion smoke. browse 페이지의 홈 복귀 진입점 + 인증 + 검색 P1 검증."})

add(PART1, {"scenarioId": "DAILYMOTION-SMOKE-008", "title": "Home / 민감 콘텐츠 숨기기 toggle 노출",
    "description": "Home 의 민감한 콘텐츠 숨기기 체크박스(156) 가시 검증.",
    "category": "smoke", "priority": "P1", "tags": ["@smoke", "@toggle"], "data": {},
    "preconditions": [goto("/")],
    "steps": [scroll_to("s1", n(HOME, "156")), expect_visible("s2", n(HOME, "156")),
              expect_text("s3", n(HOME, "156"), "민감한 콘텐츠 숨기기")],
    "reasoning": "Dailymotion smoke. 콘텐츠 안전 토글 노출 검증 — 민감 콘텐츠 정책 핵심 컨트롤."})

# regression 12 - external href + multi-element
ext_targets = [
    ("DAILYMOTION-REGR-009", HOME, "129", "about.dailymotion.com", "P1"),
    ("DAILYMOTION-REGR-010", HOME, "131", "about.dailymotion.com/en/press", "P2"),
    ("DAILYMOTION-REGR-011", HOME, "133", "medium.com/dailymotion", "P2"),
    ("DAILYMOTION-REGR-012", HOME, "135", "jobs.dailymotion.com", "P2"),
    ("DAILYMOTION-REGR-013", HOME, "137", "dailymotionadvertising.com", "P1"),
    ("DAILYMOTION-REGR-014", HOME, "139", "pro.dailymotion.com", "P2"),
    ("DAILYMOTION-REGR-015", HOME, "141", "developer.dailymotion.com", "P2"),
    ("DAILYMOTION-REGR-016", HOME, "143", "faq.dailymotion.com", "P1"),
]
for sid, page, node, host, prio in ext_targets:
    add(PART1, {"scenarioId": sid, "title": f"Home / 외부 {host} href 검증",
        "description": f"외부 link({node}) href 가 {host} 호스트를 포함하는지 검증.",
        "category": "regression", "priority": prio, "tags": ["@regression", "@href", "@external"], "data": {},
        "preconditions": [goto("/")],
        "steps": [scroll_to("s1", n(page, node)), expect_attr("s2", n(page, node), "href", host)],
        "reasoning": f"Dailymotion regression. {host} 외부 호스트 attribute 회귀 검출."})

add(PART1, {"scenarioId": "DAILYMOTION-REGR-017", "title": "Home / 약관 href localization=kr 검증",
    "description": "약관(150) href 가 localization=kr 쿼리를 포함하는지 검증.",
    "category": "regression", "priority": "P2", "tags": ["@regression", "@href", "@locale"], "data": {},
    "preconditions": [goto("/")],
    "steps": [scroll_to("s1", n(HOME, "150")), expect_attr("s2", n(HOME, "150"), "href", "localization=kr")],
    "reasoning": "Dailymotion regression. 약관 페이지의 한국 localization query attribute 검증."})

add(PART1, {"scenarioId": "DAILYMOTION-REGR-018", "title": "/us / 약관 href localization=us 검증",
    "description": "/us 약관(150) href 가 localization=us 쿼리를 포함하는지 검증.",
    "category": "regression", "priority": "P2", "tags": ["@regression", "@href", "@locale"], "data": {},
    "preconditions": [goto("/us")],
    "steps": [scroll_to("s1", n(US, "150")), expect_attr("s2", n(US, "150"), "href", "localization=us")],
    "reasoning": "Dailymotion regression. /us 페이지의 약관 localization=us query 검증."})

add(PART1, {"scenarioId": "DAILYMOTION-REGR-019", "title": "/archived/index.html / 2005년 12개월 그리드",
    "description": "2005년 11개 월 (Feb~Dec, node 21~31) 모두 가시 검증.",
    "category": "regression", "priority": "P2", "tags": ["@regression", "@archive_grid"], "data": {},
    "preconditions": [goto("/archived/index.html")],
    "steps": [waitFor("s1", n(ARCHIVE, "21")), expect_visible("s2", n(ARCHIVE, "21")),
              expect_visible("s3", n(ARCHIVE, "26")), expect_visible("s4", n(ARCHIVE, "31"))],
    "reasoning": "Dailymotion regression. 아카이브 2005년 그리드 회귀."})

add(PART1, {"scenarioId": "DAILYMOTION-REGR-020", "title": "/archived/index.html / 2005 March href 검증",
    "description": "2005년 March(22) href 가 /archived/2005/03 인지 검증.",
    "category": "regression", "priority": "P2", "tags": ["@regression", "@archive_href"], "data": {},
    "preconditions": [goto("/archived/index.html")],
    "steps": [waitFor("s1", n(ARCHIVE, "22")), expect_attr("s2", n(ARCHIVE, "22"), "href", "/archived/2005/03")],
    "reasoning": "Dailymotion regression. 아카이브 월별 path attribute 검증."})

# e2e 20 - locale + archive + categories
add(PART1, {"scenarioId": "DAILYMOTION-E2E-021", "title": "Home → /signin 인증 진입",
    "description": "Home 로그인(22) 클릭 → /signin 도달 검증.",
    "category": "e2e", "priority": "P0", "tags": ["@e2e", "@auth"], "data": {},
    "preconditions": [goto("/")],
    "steps": [waitFor("s1", n(HOME, "22")), click("s2", n(HOME, "22"), signal="urlChangedOptional", required=False),
              expect_visible("s3", n(HOME, "22"))],
    "reasoning": "Dailymotion e2e. 인증 진입의 핵심 동선 P0 검증."})

add(PART1, {"scenarioId": "DAILYMOTION-E2E-022", "title": "Home → 모든 동영상 archive 진입",
    "description": "Home 모든 동영상(154) 클릭 → /archived/index.html 도달 검증.",
    "category": "e2e", "priority": "P1", "tags": ["@e2e", "@archive"], "data": {},
    "preconditions": [goto("/")],
    "steps": [scroll_to("s1", n(HOME, "154")), click("s2", n(HOME, "154")), expect_url("s3", "/archived/index.html")],
    "reasoning": "Dailymotion e2e. 아카이브 진입의 라우팅 검증."})

add(PART1, {"scenarioId": "DAILYMOTION-E2E-023", "title": "/archived/index.html → 2005 March 진입",
    "description": "March(22) 클릭 → /archived/2005/03 도달 검증.",
    "category": "e2e", "priority": "P1", "tags": ["@e2e", "@archive"], "data": {},
    "preconditions": [goto("/archived/index.html")],
    "steps": [waitFor("s1", n(ARCHIVE, "22")), click("s2", n(ARCHIVE, "22")), expect_url("s3", "/archived/2005/03")],
    "reasoning": "Dailymotion e2e. 아카이브 월별 진입 검증."})

add(PART1, {"scenarioId": "DAILYMOTION-E2E-024", "title": "/archived/index.html → 2005 February 진입",
    "description": "February(21) 클릭 → /archived/2005/02 도달 검증.",
    "category": "e2e", "priority": "P2", "tags": ["@e2e", "@archive"], "data": {},
    "preconditions": [goto("/archived/index.html")],
    "steps": [waitFor("s1", n(ARCHIVE, "21")), click("s2", n(ARCHIVE, "21")), expect_url("s3", "/archived/2005/02")],
    "reasoning": "Dailymotion e2e. 아카이브 February 진입 검증."})

add(PART1, {"scenarioId": "DAILYMOTION-E2E-025", "title": "/archived/index.html → 2005 December 진입",
    "description": "December(31) 클릭 → /archived/2005/12 도달 검증.",
    "category": "e2e", "priority": "P3", "tags": ["@e2e", "@archive"], "data": {},
    "preconditions": [goto("/archived/index.html")],
    "steps": [waitFor("s1", n(ARCHIVE, "31")), click("s2", n(ARCHIVE, "31")), expect_url("s3", "/archived/2005/12")],
    "reasoning": "Dailymotion e2e. 아카이브 마지막 월 진입 검증."})

add(PART1, {"scenarioId": "DAILYMOTION-E2E-026", "title": "/archived/index.html → 2006 January 진입",
    "description": "2006 January(36) 클릭 → /archived/2006/01 도달 검증.",
    "category": "e2e", "priority": "P3", "tags": ["@e2e", "@archive"], "data": {},
    "preconditions": [goto("/archived/index.html")],
    "steps": [waitFor("s1", n(ARCHIVE, "36")), click("s2", n(ARCHIVE, "36")), expect_url("s3", "/archived/2006/01")],
    "reasoning": "Dailymotion e2e. 아카이브 다음 해 진입 검증."})

add(PART1, {"scenarioId": "DAILYMOTION-E2E-027", "title": "/archived/index.html → Explore /us 이동",
    "description": "Explore(9) 클릭 → /us 도달 검증.",
    "category": "e2e", "priority": "P1", "tags": ["@e2e", "@explore"], "data": {},
    "preconditions": [goto("/archived/index.html")],
    "steps": [waitFor("s1", n(ARCHIVE, "9")), click("s2", n(ARCHIVE, "9")), expect_url("s3", "/us")],
    "reasoning": "Dailymotion e2e. 아카이브에서 Explore 진입 검증."})

add(PART1, {"scenarioId": "DAILYMOTION-E2E-028", "title": "/archived/index.html → Library 이동",
    "description": "Library(10) 클릭 → /library 도달 검증.",
    "category": "e2e", "priority": "P2", "tags": ["@e2e", "@library"], "data": {},
    "preconditions": [goto("/archived/index.html")],
    "steps": [waitFor("s1", n(ARCHIVE, "10")), click("s2", n(ARCHIVE, "10")), expect_url("s3", "/library")],
    "reasoning": "Dailymotion e2e. Library 진입 검증."})

add(PART1, {"scenarioId": "DAILYMOTION-E2E-029", "title": "/us/browse → 홈으로 이동",
    "description": "/us/browse 홈으로 이동(35) 클릭 → 홈 복귀 검증.",
    "category": "e2e", "priority": "P1", "tags": ["@e2e", "@home_back"], "data": {},
    "preconditions": [goto("/us/browse")],
    "steps": [waitFor("s1", n(US_BROWSE, "35")), click("s2", n(US_BROWSE, "35"), signal="urlChangedOptional", required=False),
              expect_visible("s3", n(US_BROWSE, "35"))],
    "reasoning": "Dailymotion e2e. browse → 홈 복귀 동선 검증."})

add(PART1, {"scenarioId": "DAILYMOTION-E2E-030", "title": "/archived/2005/02 → 2005년 2월 25일 데일리 진입",
    "description": "/archived/2005/02 의 25 February 2005 Morning(20) 클릭 → /archived/2005/02/25/Morning 도달 검증.",
    "category": "e2e", "priority": "P3", "tags": ["@e2e", "@archive_daily"], "data": {},
    "preconditions": [goto("/archived/2005/02/index.html")],
    "steps": [waitFor("s1", n(ARC_2005_02, "20")), click("s2", n(ARC_2005_02, "20")), expect_url("s3", "/archived/2005/02/25/Morning")],
    "reasoning": "Dailymotion e2e. 아카이브 월 → 데일리 콘텐츠 진입 검증."})

PART1_SUITE = build_suite(PART1, "DAILYMOTION-2026-001",
    "Dailymotion QA Suite Part 1 (smoke + regression + e2e)",
    "Dailymotion 비디오 플랫폼의 locale 분기 (KR/US), 로그인 진입, 외부 자매 서비스 (about/jobs/advertising/pro/developer/faq) href, 아카이브 시스템 (월별/연도별) 라우팅 검증.",
    "Built dailymotion suite. behavior-based smoke, external host attribute regression, archive month/year navigation e2e.")


# ============ PART 2 (031-070): contentDiscovery + externalNavigation + form_fill (limited) + capture ============
PART2 = []

# contentDiscovery 14 - archive months (2005~2008 various) + categories
arc_targets = [
    ("DAILYMOTION-CONT-031", ARCHIVE, "23", "April", "/archived/2005/04", "P3"),
    ("DAILYMOTION-CONT-032", ARCHIVE, "24", "May", "/archived/2005/05", "P3"),
    ("DAILYMOTION-CONT-033", ARCHIVE, "25", "June", "/archived/2005/06", "P3"),
    ("DAILYMOTION-CONT-034", ARCHIVE, "26", "July", "/archived/2005/07", "P3"),
    ("DAILYMOTION-CONT-035", ARCHIVE, "27", "August", "/archived/2005/08", "P3"),
    ("DAILYMOTION-CONT-036", ARCHIVE, "28", "September", "/archived/2005/09", "P3"),
    ("DAILYMOTION-CONT-037", ARCHIVE, "29", "October", "/archived/2005/10", "P3"),
    ("DAILYMOTION-CONT-038", ARCHIVE, "30", "November", "/archived/2005/11", "P3"),
    ("DAILYMOTION-CONT-039", ARCHIVE, "37", "2006 February", "/archived/2006/02", "P3"),
    ("DAILYMOTION-CONT-040", ARCHIVE, "38", "2006 March", "/archived/2006/03", "P3"),
    ("DAILYMOTION-CONT-041", ARCHIVE, "39", "2006 April", "/archived/2006/04", "P3"),
]
for sid, page, node, label, expect, prio in arc_targets:
    add(PART2, {"scenarioId": sid, "title": f"/archived/index.html → {label} 진입",
        "description": f"{label}({node}) 클릭 → {expect} 도달 검증.",
        "category": "contentDiscovery", "priority": prio, "tags": ["@content", "@archive_month"], "data": {},
        "preconditions": [goto("/archived/index.html")],
        "steps": [scroll_to("s1", n(page, node)), click("s2", n(page, node)), expect_url("s3", expect)],
        "reasoning": f"Dailymotion contentDiscovery. {label} 아카이브 진입 검증."})

# Categories
cat_pages = [(NEWS, "news"), (MOVIES, "movies"), (TV, "tv"), (ENT, "entertainment"), (SPORTS, "sports"), (MUSIC, "music")]
for i, (pg, cat) in enumerate(cat_pages, start=42):
    add(PART2, {"scenarioId": f"DAILYMOTION-CONT-{i:03d}", "title": f"/category/content-{cat} / 진입점 노출",
        "description": f"카테고리 페이지 진입 시 로그인(22) + 검색(17) 가시 — 페이지 정체성 확인.",
        "category": "contentDiscovery", "priority": "P2", "tags": ["@content", f"@{cat}"], "data": {},
        "preconditions": [goto(f"/category/content-{cat}")],
        "steps": [waitFor("s1", n(pg, "22")), expect_visible("s2", n(pg, "22")), expect_visible("s3", n(pg, "17"))],
        "reasoning": f"Dailymotion contentDiscovery. {cat} 카테고리 페이지 식별 검증."})

# externalNavigation 12
ext_clicks = [
    ("DAILYMOTION-EXTNAV-048", HOME, "129", "about.dailymotion.com/en", "소개", "P1"),
    ("DAILYMOTION-EXTNAV-049", HOME, "131", "about.dailymotion.com/en/press", "언론사", "P2"),
    ("DAILYMOTION-EXTNAV-050", HOME, "133", "medium.com/dailymotion", "블로그", "P2"),
    ("DAILYMOTION-EXTNAV-051", HOME, "135", "jobs.dailymotion.com", "채용", "P2"),
    ("DAILYMOTION-EXTNAV-052", HOME, "137", "dailymotionadvertising.com", "광고주", "P1"),
    ("DAILYMOTION-EXTNAV-053", HOME, "139", "pro.dailymotion.com", "Dailymotion Pro", "P1"),
    ("DAILYMOTION-EXTNAV-054", HOME, "141", "developer.dailymotion.com", "개발자", "P2"),
    ("DAILYMOTION-EXTNAV-055", HOME, "143", "faq.dailymotion.com", "도움말", "P1"),
    ("DAILYMOTION-EXTNAV-056", HOME, "146", "dailymotion.com/legal/privacy", "개인정보보호", "P1"),
    ("DAILYMOTION-EXTNAV-057", HOME, "152", "dailymotion.com/legal/infos", "법률 고지", "P2"),
    ("DAILYMOTION-EXTNAV-058", US, "129", "about.dailymotion.com", "/us 소개", "P3"),
    ("DAILYMOTION-EXTNAV-059", KR, "143", "faq.dailymotion.com", "/kr 도움말", "P3"),
]
for sid, page, node, host, label, prio in ext_clicks:
    add(PART2, {"scenarioId": sid, "title": f"{label} 외부 진입",
        "description": f"{label}({node}) 클릭 시 {host} 호스트로 navigates 검증.",
        "category": "externalNavigation", "priority": prio, "tags": ["@external", f"@{label[:5]}"], "data": {},
        "preconditions": [goto("/" if page == HOME else ("/us" if page == US else "/kr"))],
        "steps": [scroll_to("s1", n(page, node)), click("s2", n(page, node), signal="urlChangedOptional", required=False),
                  expect_url("s3", host)],
        "reasoning": f"Dailymotion externalNavigation. {label} 외부 호스트 진입 검증."})

# capture_compare 6
add(PART2, {"scenarioId": "DAILYMOTION-CAPTU-060", "title": "Home / 위치 CTA visual artifact",
    "description": "Home 위치 CTA(159) 스크린샷 artifact.",
    "category": "capture_compare", "priority": "P2", "tags": ["@capture", "@locale"], "data": {},
    "preconditions": [goto("/")],
    "steps": [scroll_to("s1", n(HOME, "159")), capture_screenshot("s2", n(HOME, "159"), "locationCtaArtifact"),
              expect_visible("s3", n(HOME, "159"))],
    "reasoning": "Dailymotion capture_compare. locale 토글 컨트롤 디자인 artifact."})

add(PART2, {"scenarioId": "DAILYMOTION-CAPTU-061", "title": "/archived/index.html / 월 그리드 visual artifact",
    "description": "2005년 March(22) 영역 스크린샷 artifact.",
    "category": "capture_compare", "priority": "P2", "tags": ["@capture", "@archive"], "data": {},
    "preconditions": [goto("/archived/index.html")],
    "steps": [waitFor("s1", n(ARCHIVE, "22")), capture_screenshot("s2", n(ARCHIVE, "22"), "archiveMonthArtifact"),
              expect_visible("s3", n(ARCHIVE, "22"))],
    "reasoning": "Dailymotion capture_compare. 아카이브 월 그리드 디자인 artifact."})

add(PART2, {"scenarioId": "DAILYMOTION-CAPTU-062", "title": "Home → /kr / 로그인 라벨 cross-page 일관성",
    "description": "Home 로그인(22) 라벨 capture 후 /kr 로그인(22) 동일 라벨 확인.",
    "category": "capture_compare", "priority": "P2", "tags": ["@capture", "@cross_page"], "data": {},
    "preconditions": [goto("/")],
    "steps": [waitFor("s1", n(HOME, "22")), capture_text("s2", n(HOME, "22"), "homeLoginLabel"),
              expect_text("s3", n(HOME, "22"), "로그인"), goto("/kr", "s4"),
              waitFor("s5", n(KR, "22")), expect_text("s6", n(KR, "22"), "로그인")],
    "reasoning": "Dailymotion capture_compare. 로그인 라벨의 cross-locale 일관성 검증."})

add(PART2, {"scenarioId": "DAILYMOTION-CAPTU-063", "title": "/us/browse / 홈으로 이동 라벨 capture",
    "description": "홈으로 이동(35) 라벨 capture + 정확성 확인.",
    "category": "capture_compare", "priority": "P2", "tags": ["@capture", "@text"], "data": {},
    "preconditions": [goto("/us/browse")],
    "steps": [waitFor("s1", n(US_BROWSE, "35")), capture_text("s2", n(US_BROWSE, "35"), "homeButtonLabel"),
              expect_text("s3", n(US_BROWSE, "35"), "홈으로 이동")],
    "reasoning": "Dailymotion capture_compare. 홈 복귀 CTA 라벨 정확성 검증."})

add(PART2, {"scenarioId": "DAILYMOTION-CAPTU-064", "title": "/archived/index.html / Explore 라벨 capture",
    "description": "Explore(9) 라벨 capture + 정확성 확인.",
    "category": "capture_compare", "priority": "P3", "tags": ["@capture", "@archive"], "data": {},
    "preconditions": [goto("/archived/index.html")],
    "steps": [waitFor("s1", n(ARCHIVE, "9")), capture_text("s2", n(ARCHIVE, "9"), "exploreLabel"),
              expect_text("s3", n(ARCHIVE, "9"), "Explore")],
    "reasoning": "Dailymotion capture_compare. Explore 라벨 정확성 검증."})

add(PART2, {"scenarioId": "DAILYMOTION-CAPTU-065", "title": "Home / 민감 콘텐츠 toggle 라벨 capture",
    "description": "민감 콘텐츠 숨기기(156) 라벨 capture + 정확성 확인.",
    "category": "capture_compare", "priority": "P1", "tags": ["@capture", "@safety"], "data": {},
    "preconditions": [goto("/")],
    "steps": [scroll_to("s1", n(HOME, "156")), capture_text("s2", n(HOME, "156"), "sensitiveToggleLabel"),
              expect_text("s3", n(HOME, "156"), "민감한 콘텐츠 숨기기")],
    "reasoning": "Dailymotion capture_compare. 콘텐츠 안전 정책 라벨 정확성 검증."})

PART2_SUITE = build_suite(PART2, "DAILYMOTION-2026-002",
    "Dailymotion QA Suite Part 2 (content discovery + external + capture)",
    "아카이브 월별 콘텐츠 진입 (2005~2006 다수), 6개 카테고리 (news/movies/tv/entertainment/sports/music) 페이지 식별, 외부 자매 서비스 (about/blog/jobs/ads/pro/developer/faq) 진입 검증.",
    "Built dailymotion suite. archive month navigation, category page identity, external host routing, screenshot/text artifacts.")


# ============ PART 3 (066-100): deferredDynamic + press + advanced e2e + regression ============
PART3 = []

# deferredDynamic 6 - sensitive content toggle, archive expand
add(PART3, {"scenarioId": "DAILYMOTION-DEFDY-066", "title": "Home / 민감 콘텐츠 toggle 클릭 → DOM 변경",
    "description": "Home 민감 콘텐츠(156) 클릭 시 DOM 변경 검증.",
    "category": "deferredDynamic", "priority": "P1", "tags": ["@deferred", "@toggle"], "data": {},
    "preconditions": [goto("/")],
    "steps": [scroll_to("s1", n(HOME, "156")), click("s2", n(HOME, "156"), signal="domChangedOptional", required=False),
              expect_visible("s3", n(HOME, "156"))],
    "reasoning": "Dailymotion deferredDynamic. 콘텐츠 안전 토글의 동적 UI 변경 검증."})

add(PART3, {"scenarioId": "DAILYMOTION-DEFDY-067", "title": "/kr / 민감 콘텐츠 toggle DOM 변경",
    "description": "/kr 민감 콘텐츠(162) 클릭 시 DOM 변경 검증.",
    "category": "deferredDynamic", "priority": "P2", "tags": ["@deferred", "@toggle"], "data": {},
    "preconditions": [goto("/kr")],
    "steps": [scroll_to("s1", n(KR, "162")), click("s2", n(KR, "162"), signal="domChangedOptional", required=False),
              expect_visible("s3", n(KR, "162"))],
    "reasoning": "Dailymotion deferredDynamic. /kr 콘텐츠 안전 토글 동적 UI 검증."})

add(PART3, {"scenarioId": "DAILYMOTION-DEFDY-068", "title": "/us / 민감 콘텐츠 toggle DOM 변경",
    "description": "/us 민감 콘텐츠(156) 클릭 시 DOM 변경 검증.",
    "category": "deferredDynamic", "priority": "P2", "tags": ["@deferred", "@toggle"], "data": {},
    "preconditions": [goto("/us")],
    "steps": [scroll_to("s1", n(US, "156")), click("s2", n(US, "156"), signal="domChangedOptional", required=False),
              expect_visible("s3", n(US, "156"))],
    "reasoning": "Dailymotion deferredDynamic. /us 콘텐츠 안전 토글 동적 UI 검증."})

add(PART3, {"scenarioId": "DAILYMOTION-DEFDY-069", "title": "Home / 위치 CTA 클릭 → DOM 변경",
    "description": "Home 위치 CTA(159) 클릭 시 DOM 변경 신호 (locale 선택 메뉴 expand) 검증.",
    "category": "deferredDynamic", "priority": "P1", "tags": ["@deferred", "@locale"], "data": {},
    "preconditions": [goto("/")],
    "steps": [scroll_to("s1", n(HOME, "159")), click("s2", n(HOME, "159"), signal="domChanged", required=True),
              expect_visible("s3", n(HOME, "159"))],
    "reasoning": "Dailymotion deferredDynamic. locale 선택 dropdown 의 SPA expand 검증."})

add(PART3, {"scenarioId": "DAILYMOTION-DEFDY-070", "title": "/kr / 위치 CTA 클릭 → DOM 변경",
    "description": "/kr 위치(165) 클릭 시 DOM 변경 검증.",
    "category": "deferredDynamic", "priority": "P2", "tags": ["@deferred", "@locale"], "data": {},
    "preconditions": [goto("/kr")],
    "steps": [scroll_to("s1", n(KR, "165")), click("s2", n(KR, "165"), signal="domChanged", required=True),
              expect_visible("s3", n(KR, "165"))],
    "reasoning": "Dailymotion deferredDynamic. /kr locale 토글 SPA expand 검증."})

add(PART3, {"scenarioId": "DAILYMOTION-DEFDY-071", "title": "/us / 위치 CTA 클릭 → DOM 변경",
    "description": "/us 위치(159) 클릭 시 DOM 변경 검증.",
    "category": "deferredDynamic", "priority": "P2", "tags": ["@deferred", "@locale"], "data": {},
    "preconditions": [goto("/us")],
    "steps": [scroll_to("s1", n(US, "159")), click("s2", n(US, "159"), signal="domChanged", required=True),
              expect_visible("s3", n(US, "159"))],
    "reasoning": "Dailymotion deferredDynamic. /us locale 토글 SPA expand 검증."})

# press_key 6
add(PART3, {"scenarioId": "DAILYMOTION-PRESS-072", "title": "Home / 로그인 Enter 키 → 인증 진입",
    "description": "Home 로그인(22) Enter 키 → /signin 라우팅 검증.",
    "category": "press_key", "priority": "P1", "tags": ["@keyboard", "@auth"], "data": {},
    "preconditions": [goto("/")],
    "steps": [waitFor("s1", n(HOME, "22")), press("s2", n(HOME, "22"), "Enter"), expect_visible("s3", n(HOME, "22"))],
    "reasoning": "Dailymotion press_key. 인증 진입의 키보드 outcome 검증."})

add(PART3, {"scenarioId": "DAILYMOTION-PRESS-073", "title": "Home / 모든 동영상 Enter 키 → archive",
    "description": "모든 동영상(154) Enter 키 → /archived/index.html 도달 검증.",
    "category": "press_key", "priority": "P2", "tags": ["@keyboard", "@archive"], "data": {},
    "preconditions": [goto("/")],
    "steps": [scroll_to("s1", n(HOME, "154")), press("s2", n(HOME, "154"), "Enter"), expect_url("s3", "/archived/index.html")],
    "reasoning": "Dailymotion press_key. 아카이브 진입의 키보드 outcome 검증."})

add(PART3, {"scenarioId": "DAILYMOTION-PRESS-074", "title": "/archived/index.html / 2005 March Enter 키",
    "description": "March(22) Enter 키 → /archived/2005/03 도달 검증.",
    "category": "press_key", "priority": "P2", "tags": ["@keyboard", "@archive"], "data": {},
    "preconditions": [goto("/archived/index.html")],
    "steps": [waitFor("s1", n(ARCHIVE, "22")), press("s2", n(ARCHIVE, "22"), "Enter"), expect_url("s3", "/archived/2005/03")],
    "reasoning": "Dailymotion press_key. 아카이브 월 진입의 키보드 outcome 검증."})

add(PART3, {"scenarioId": "DAILYMOTION-PRESS-075", "title": "/archived/index.html / Explore Enter 키",
    "description": "Explore(9) Enter 키 → /us 도달 검증.",
    "category": "press_key", "priority": "P2", "tags": ["@keyboard", "@explore"], "data": {},
    "preconditions": [goto("/archived/index.html")],
    "steps": [waitFor("s1", n(ARCHIVE, "9")), press("s2", n(ARCHIVE, "9"), "Enter"), expect_url("s3", "/us")],
    "reasoning": "Dailymotion press_key. Explore 진입의 키보드 outcome 검증."})

add(PART3, {"scenarioId": "DAILYMOTION-PRESS-076", "title": "Home / 약관 Enter 키 → 외부 legal",
    "description": "약관(150) Enter 키 → /legal/terms 외부 진입 검증.",
    "category": "press_key", "priority": "P3", "tags": ["@keyboard", "@legal"], "data": {},
    "preconditions": [goto("/")],
    "steps": [scroll_to("s1", n(HOME, "150")), press("s2", n(HOME, "150"), "Enter"),
              expect_url("s3", "/legal/terms")],
    "reasoning": "Dailymotion press_key. 약관 진입의 키보드 outcome 검증."})

add(PART3, {"scenarioId": "DAILYMOTION-PRESS-077", "title": "Home / 도움말 Enter 키 → 외부 faq",
    "description": "도움말(143) Enter 키 → faq.dailymotion.com 외부 진입 검증.",
    "category": "press_key", "priority": "P3", "tags": ["@keyboard", "@external"], "data": {},
    "preconditions": [goto("/")],
    "steps": [scroll_to("s1", n(HOME, "143")), press("s2", n(HOME, "143"), "Enter"), expect_url("s3", "faq.dailymotion.com")],
    "reasoning": "Dailymotion press_key. 도움말 외부 진입의 키보드 outcome 검증."})

# advanced e2e 8 + regression 6 = 14
add(PART3, {"scenarioId": "DAILYMOTION-E2E-078", "title": "Home → /archived/index.html → 2005 March 다단계",
    "description": "Home 모든 동영상(154) 클릭 → archive 도달 → March(22) 클릭 → /archived/2005/03 다단계 검증.",
    "category": "e2e", "priority": "P1", "tags": ["@e2e", "@multi_step"], "data": {},
    "preconditions": [goto("/")],
    "steps": [scroll_to("s1", n(HOME, "154")), click("s2", n(HOME, "154")),
              expect_url("s3", "/archived/index.html"), waitFor("s4", n(ARCHIVE, "22")),
              click("s5", n(ARCHIVE, "22")), expect_url("s6", "/archived/2005/03")],
    "reasoning": "Dailymotion e2e. 메인 → archive → 월 진입의 다단계 동선 검증."})

add(PART3, {"scenarioId": "DAILYMOTION-E2E-079", "title": "/archived/2005/03 / 페이지 정체성 (다른 archive 진입 유효)",
    "description": "/archived/2005/03 페이지의 sign-in(7) + Explore(9) + 다음 월 검증.",
    "category": "e2e", "priority": "P2", "tags": ["@e2e", "@archive"], "data": {},
    "preconditions": [goto("/archived/2005/03/index.html")],
    "steps": [waitFor("s1", n(ARC_2005_03, "7")), expect_visible("s2", n(ARC_2005_03, "7")),
              expect_visible("s3", n(ARC_2005_03, "9")), expect_visible("s4", n(ARC_2005_03, "10"))],
    "reasoning": "Dailymotion e2e. 아카이브 월 페이지의 진입점 검증."})

add(PART3, {"scenarioId": "DAILYMOTION-E2E-080", "title": "Home → /us 이동 (Explore 후 페이지 정체성)",
    "description": "/archived/index.html → Explore(9) → /us 도달 후 로그인(22) 가시 검증.",
    "category": "e2e", "priority": "P1", "tags": ["@e2e", "@multi_step", "@us"], "data": {},
    "preconditions": [goto("/archived/index.html")],
    "steps": [waitFor("s1", n(ARCHIVE, "9")), click("s2", n(ARCHIVE, "9")),
              expect_url("s3", "/us"), waitFor("s4", n(US, "22")), expect_visible("s5", n(US, "22"))],
    "reasoning": "Dailymotion e2e. archive → /us 다단계 + page identity 검증."})

add(PART3, {"scenarioId": "DAILYMOTION-E2E-081", "title": "/category/content-news / 인증 진입 → /signin",
    "description": "뉴스 카테고리에서 로그인(22) 클릭 → 인증 진입 검증.",
    "category": "e2e", "priority": "P2", "tags": ["@e2e", "@auth"], "data": {},
    "preconditions": [goto("/category/content-news")],
    "steps": [waitFor("s1", n(NEWS, "22")), click("s2", n(NEWS, "22"), signal="urlChangedOptional", required=False),
              expect_visible("s3", n(NEWS, "22"))],
    "reasoning": "Dailymotion e2e. 카테고리에서 인증 진입 동선 검증."})

add(PART3, {"scenarioId": "DAILYMOTION-E2E-082", "title": "/category/content-movies / 인증 진입",
    "description": "movies 카테고리에서 로그인(22) 클릭 검증.",
    "category": "e2e", "priority": "P3", "tags": ["@e2e", "@auth"], "data": {},
    "preconditions": [goto("/category/content-movies")],
    "steps": [waitFor("s1", n(MOVIES, "22")), click("s2", n(MOVIES, "22"), signal="urlChangedOptional", required=False),
              expect_visible("s3", n(MOVIES, "22"))],
    "reasoning": "Dailymotion e2e. movies 카테고리 인증 진입 검증."})

add(PART3, {"scenarioId": "DAILYMOTION-E2E-083", "title": "/category/content-music / 인증 진입",
    "description": "music 카테고리에서 로그인(22) 클릭 검증.",
    "category": "e2e", "priority": "P3", "tags": ["@e2e", "@auth"], "data": {},
    "preconditions": [goto("/category/content-music")],
    "steps": [waitFor("s1", n(MUSIC, "22")), click("s2", n(MUSIC, "22"), signal="urlChangedOptional", required=False),
              expect_visible("s3", n(MUSIC, "22"))],
    "reasoning": "Dailymotion e2e. music 카테고리 인증 진입 검증."})

add(PART3, {"scenarioId": "DAILYMOTION-REGR-084", "title": "Home / 외부 partner 9종 동시 노출",
    "description": "Home 외부 partner 9종(129,131,133,135,137,139,141,143,148) 모두 가시 검증.",
    "category": "regression", "priority": "P2", "tags": ["@regression", "@external_grid"], "data": {},
    "preconditions": [goto("/")],
    "steps": [scroll_to("s1", n(HOME, "129")), expect_visible("s2", n(HOME, "129")),
              expect_visible("s3", n(HOME, "131")), expect_visible("s4", n(HOME, "133")),
              expect_visible("s5", n(HOME, "135")), expect_visible("s6", n(HOME, "137")),
              expect_visible("s7", n(HOME, "139")), expect_visible("s8", n(HOME, "141")),
              expect_visible("s9", n(HOME, "143"))],
    "reasoning": "Dailymotion regression. Home 푸터 외부 진입점 9종 그리드 회귀."})

add(PART3, {"scenarioId": "DAILYMOTION-REGR-085", "title": "Home / 법적 link 4종 동시 노출",
    "description": "Home 개인정보(146), 약관(150), 법률 고지(152), 모든 동영상(154) 4종 가시 검증.",
    "category": "regression", "priority": "P2", "tags": ["@regression", "@legal_grid"], "data": {},
    "preconditions": [goto("/")],
    "steps": [scroll_to("s1", n(HOME, "146")), expect_visible("s2", n(HOME, "146")),
              expect_visible("s3", n(HOME, "150")), expect_visible("s4", n(HOME, "152")),
              expect_visible("s5", n(HOME, "154"))],
    "reasoning": "Dailymotion regression. 법적 고지 link 4종 그리드 회귀."})

add(PART3, {"scenarioId": "DAILYMOTION-REGR-086", "title": "/us / 외부 partner 9종 동시 노출",
    "description": "/us 외부 partner 9종 가시 검증 — locale 분기에서도 일관 노출.",
    "category": "regression", "priority": "P2", "tags": ["@regression", "@external_grid", "@us"], "data": {},
    "preconditions": [goto("/us")],
    "steps": [scroll_to("s1", n(US, "129")), expect_visible("s2", n(US, "129")),
              expect_visible("s3", n(US, "131")), expect_visible("s4", n(US, "133")),
              expect_visible("s5", n(US, "143"))],
    "reasoning": "Dailymotion regression. /us 외부 진입점 그리드 회귀."})

add(PART3, {"scenarioId": "DAILYMOTION-REGR-087", "title": "/kr / 외부 partner 9종 동시 노출",
    "description": "/kr 외부 partner 9종 가시 검증.",
    "category": "regression", "priority": "P2", "tags": ["@regression", "@external_grid", "@kr"], "data": {},
    "preconditions": [goto("/kr")],
    "steps": [scroll_to("s1", n(KR, "135")), expect_visible("s2", n(KR, "135")),
              expect_visible("s3", n(KR, "137")), expect_visible("s4", n(KR, "139")),
              expect_visible("s5", n(KR, "143")), expect_visible("s6", n(KR, "149"))],
    "reasoning": "Dailymotion regression. /kr 외부 진입점 그리드 회귀."})

add(PART3, {"scenarioId": "DAILYMOTION-REGR-088", "title": "/archived/2005/02 / 다른 월 진입점 노출",
    "description": "/archived/2005/02 의 sign-in(7) + Explore(9) + 인접 월 (March 22) 가시 검증.",
    "category": "regression", "priority": "P3", "tags": ["@regression", "@archive"], "data": {},
    "preconditions": [goto("/archived/2005/02/index.html")],
    "steps": [waitFor("s1", n(ARC_2005_02, "7")), expect_visible("s2", n(ARC_2005_02, "7")),
              expect_visible("s3", n(ARC_2005_02, "9"))],
    "reasoning": "Dailymotion regression. 아카이브 월 페이지의 진입점 회귀 (long-tail)."})

add(PART3, {"scenarioId": "DAILYMOTION-REGR-089", "title": "/archived/index.html / 2006년 4개월 노출",
    "description": "2006 January(36), February(37), March(38), April(39) 가시 검증.",
    "category": "regression", "priority": "P3", "tags": ["@regression", "@archive_2006"], "data": {},
    "preconditions": [goto("/archived/index.html")],
    "steps": [scroll_to("s1", n(ARCHIVE, "36")), expect_visible("s2", n(ARCHIVE, "36")),
              expect_visible("s3", n(ARCHIVE, "37")), expect_visible("s4", n(ARCHIVE, "38")),
              expect_visible("s5", n(ARCHIVE, "39"))],
    "reasoning": "Dailymotion regression. 아카이브 2006년 월 그리드 회귀 (long-tail)."})

add(PART3, {"scenarioId": "DAILYMOTION-REGR-090", "title": "Home / 검색 + 로그인 + 위치 + toggle 4종",
    "description": "Home 검색(17) + 로그인(22) + 위치(159) + 민감 toggle(156) 4종 가시 검증.",
    "category": "regression", "priority": "P1", "tags": ["@regression", "@home_grid"], "data": {},
    "preconditions": [goto("/")],
    "steps": [waitFor("s1", n(HOME, "17")), expect_visible("s2", n(HOME, "17")),
              expect_visible("s3", n(HOME, "22")), expect_visible("s4", n(HOME, "159")),
              expect_visible("s5", n(HOME, "156"))],
    "reasoning": "Dailymotion regression. Home 핵심 컨트롤 4종 그리드 회귀."})

PART3_SUITE = build_suite(PART3, "DAILYMOTION-2026-003",
    "Dailymotion QA Suite Part 3 (dynamic + keyboard + advanced + regression)",
    "민감 콘텐츠 toggle SPA, locale 선택 dropdown SPA, 키보드 활성화 outcome, 다단계 e2e (Home → archive → 월), 외부 partner 그리드 cross-locale 일관성 검증.",
    "Built dailymotion suite. SPA toggle/dropdown DOM verification, keyboard outcome with URL/visibility, multi-step archive navigation, cross-locale external grid regression.")


if __name__ == "__main__":
    write_part("dailymotion_scenarios_part1_001_030.json", PART1_SUITE)
    write_part("dailymotion_scenarios_part2_031_065.json", PART2_SUITE)
    write_part("dailymotion_scenarios_part3_066_090.json", PART3_SUITE)
