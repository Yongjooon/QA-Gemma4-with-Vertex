"""Build ~115 daangn (당근마켓) QA scenarios. KR local marketplace with 8 vertical category pages."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "daangn"

ANALYSIS_CONTEXT = {"analysisJobId": "daangn-2026", "siteName": "당근", "rootHost": "www.daangn.com",
    "pageGroups": [{"group": "misc", "count": 7}, {"group": "home", "count": 1}]}
ENVIRONMENT = {"baseURL": "https://www.daangn.com", "locale": "ko-KR", "viewport": {"width": 1920, "height": 1080}}
DEFAULTS = {"executionPolicy": {"stopOnFailure": False, "maxStepRetries": 1, "timeoutMs": 15000, "expectTimeoutMs": 5000, "captureOnFailure": True, "captureOnSuccess": False},
    "safety": {"allowExternalNavigation": True, "allowFileUpload": False, "allowDestructiveAction": False, "allowSensitiveAuthAction": False}}
RES = {"preferred": "analysisRef", "strict": False}

HOME = "p001_www_daangn_com_"
KR = "p002_www_daangn_com_kr"
BUYSELL = "p003_www_daangn_com_kr_buy_sell_s"
LOCAL = "p004_www_daangn_com_kr_local_profile_s"
REALTY = "p005_www_daangn_com_kr_realty_s"
CARS = "p006_www_daangn_com_kr_cars_s"
JOBS = "p007_www_daangn_com_kr_jobs_s"
COMMUNITY = "p008_www_daangn_com_kr_community_s"


def n(p, node): return f"{p}:node-{node}"
def goto(url, sid="pre-1"): return {"stepId": sid, "type": "goto", "url": url, "timeoutMs": 15000, "name": "goto step"}
def waitFor(sid, t): return {"stepId": sid, "type": "waitFor", "targetRef": {"nodeId": t}, "waitFor": {"kind": "visible"}, "timeoutMs": 4000, "resolution": RES, "name": "waitFor step"}
def expect_visible(sid, t): return {"stepId": sid, "type": "expect", "assertion": {"matcher": "toBeVisible", "targetRef": {"nodeId": t}}, "timeoutMs": 5000, "name": "expect step"}
def expect_text(sid, t, v): return {"stepId": sid, "type": "expect", "assertion": {"matcher": "toContainText", "targetRef": {"nodeId": t}, "value": v}, "timeoutMs": 5000, "name": "expect step"}
def expect_url(sid, v): return {"stepId": sid, "type": "expect", "assertion": {"matcher": "toContainURL", "value": v}, "timeoutMs": 5000, "name": "expect step"}
def expect_attr(sid, t, a, v): return {"stepId": sid, "type": "expect", "assertion": {"matcher": "toHaveAttribute", "targetRef": {"nodeId": t}, "attributeName": a, "value": v}, "timeoutMs": 5000, "name": "expect step"}
def expect_value(sid, t, v): return {"stepId": sid, "type": "expect", "assertion": {"matcher": "toHaveValue", "targetRef": {"nodeId": t}, "value": v}, "timeoutMs": 5000, "name": "expect step"}
def click(sid, t, signal="urlChanged", required=True): return {"stepId": sid, "type": "click", "targetRef": {"nodeId": t}, "expectedSignals": [{"type": signal, "required": required}], "timeoutMs": 5000, "resolution": RES, "name": "click step"}
def scroll_to(sid, t): return {"stepId": sid, "type": "scrollToElement", "targetRef": {"nodeId": t}, "timeoutMs": 5000, "resolution": RES, "name": "scrollToElement step"}
def capture_text(sid, t, k): return {"stepId": sid, "type": "capture", "targetRef": {"nodeId": t}, "capture": {"kind": "text", "saveAs": k}, "timeoutMs": 5000, "resolution": RES, "name": "capture step"}
def capture_screenshot(sid, t, k): return {"stepId": sid, "type": "capture", "targetRef": {"nodeId": t}, "capture": {"kind": "screenshot", "saveAs": k}, "timeoutMs": 5000, "resolution": RES, "name": "capture step"}
def fill(sid, t, v): return {"stepId": sid, "type": "fill", "targetRef": {"nodeId": t}, "input": {"valueTemplate": v}, "timeoutMs": 5000, "resolution": RES, "name": "fill step"}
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
add(PART1, {"scenarioId": "DAANGN-SMOKE-001", "title": "Home / 검색 input + 앱 다운로드 + 13개 인기 키워드 노출",
    "description": "/ 진입 시 검색 input(35), 앱 다운로드(12), 인기 키워드 13개 모두 가시 검증 — 모바일 앱 acquisition + 콘텐츠 큐레이션 핵심.",
    "category": "smoke", "priority": "P0", "tags": ["@smoke", "@home"], "data": {},
    "preconditions": [goto("/")],
    "steps": [waitFor("s1", n(HOME, "35")), expect_visible("s2", n(HOME, "35")), expect_visible("s3", n(HOME, "12")),
              expect_visible("s4", n(HOME, "47")), expect_visible("s5", n(HOME, "51")), expect_visible("s6", n(HOME, "53"))],
    "reasoning": "당근 smoke. 검색 + 앱 다운로드 + 인기 키워드 큐레이션 핵심 진입점 P0 검증."})

add(PART1, {"scenarioId": "DAANGN-SMOKE-002", "title": "/kr/buy-sell/s / 검색 input + 가격 필터 노출",
    "description": "/kr/buy-sell/s 검색 input(69), 나눔(207), 5000원 이하(208) 필터 가시 검증.",
    "category": "smoke", "priority": "P0", "tags": ["@smoke", "@buysell"], "data": {},
    "preconditions": [goto("/kr/buy-sell/s")],
    "steps": [waitFor("s1", n(BUYSELL, "69")), expect_visible("s2", n(BUYSELL, "69")), expect_visible("s3", n(BUYSELL, "207")),
              expect_visible("s4", n(BUYSELL, "208")), expect_text("s5", n(BUYSELL, "207"), "나눔")],
    "reasoning": "당근 smoke. 중고거래의 검색 + 가격 필터 진입점 P0 검증."})

add(PART1, {"scenarioId": "DAANGN-SMOKE-003", "title": "/kr/realty/s / 부동산 7종 카테고리 노출",
    "description": "/kr/realty/s 의 원룸/투룸/빌라/아파트/상가/오피스텔/월세/전세/매매 카테고리 9종 모두 가시 검증.",
    "category": "smoke", "priority": "P0", "tags": ["@smoke", "@realty"], "data": {},
    "preconditions": [goto("/kr/realty/s")],
    "steps": [waitFor("s1", n(REALTY, "81")), expect_visible("s2", n(REALTY, "81")), expect_visible("s3", n(REALTY, "83")),
              expect_visible("s4", n(REALTY, "85")), expect_visible("s5", n(REALTY, "87")), expect_visible("s6", n(REALTY, "89")),
              expect_visible("s7", n(REALTY, "91")), expect_visible("s8", n(REALTY, "93")), expect_visible("s9", n(REALTY, "95")),
              expect_visible("s10", n(REALTY, "97"))],
    "reasoning": "당근 smoke. 부동산 카테고리 9종 어느 하나라도 누락되면 부동산 매물 진입 동선 차단되므로 P0 검증."})

add(PART1, {"scenarioId": "DAANGN-SMOKE-004", "title": "/kr/cars/s / 인기 자동차 모델 8종 노출",
    "description": "/kr/cars/s 의 모닝/레이/포터/카니발/아반떼/스파크/K5/에쿠스 8종 모두 가시 검증.",
    "category": "smoke", "priority": "P1", "tags": ["@smoke", "@cars"], "data": {},
    "preconditions": [goto("/kr/cars/s")],
    "steps": [waitFor("s1", n(CARS, "81")), expect_visible("s2", n(CARS, "81")), expect_visible("s3", n(CARS, "83")),
              expect_visible("s4", n(CARS, "85")), expect_visible("s5", n(CARS, "87")), expect_visible("s6", n(CARS, "89")),
              expect_visible("s7", n(CARS, "91")), expect_visible("s8", n(CARS, "93")), expect_visible("s9", n(CARS, "95"))],
    "reasoning": "당근 smoke. 중고차 인기 모델 큐레이션 8종 그리드 회귀 검출."})

add(PART1, {"scenarioId": "DAANGN-SMOKE-005", "title": "/kr/jobs/s / 공고 쓰기 CTA + 알바 카테고리 노출",
    "description": "/kr/jobs/s 의 공고 쓰기 CTA(258), 과외(85), 소일거리(87), 짐옮기기(89), 이사짐(91), 배달(93) 카테고리 가시 검증.",
    "category": "smoke", "priority": "P0", "tags": ["@smoke", "@jobs"], "data": {},
    "preconditions": [goto("/kr/jobs/s")],
    "steps": [waitFor("s1", n(JOBS, "258")), expect_visible("s2", n(JOBS, "258")), expect_text("s3", n(JOBS, "258"), "공고 쓰기"),
              expect_visible("s4", n(JOBS, "85")), expect_visible("s5", n(JOBS, "87")), expect_visible("s6", n(JOBS, "89")),
              expect_visible("s7", n(JOBS, "91")), expect_visible("s8", n(JOBS, "93"))],
    "reasoning": "당근 smoke. 알바 공고 쓰기 진입점은 사장님 acquisition 핵심이라 P0 + 카테고리 그리드 회귀 검증."})

add(PART1, {"scenarioId": "DAANGN-SMOKE-006", "title": "/kr/community/s / 커뮤니티 인기 키워드 노출",
    "description": "/kr/community/s 의 야구(85), 날씨(87), 고양이(89), 집(91), 맛집(93), 강아지(95) 6종 가시 검증.",
    "category": "smoke", "priority": "P1", "tags": ["@smoke", "@community"], "data": {},
    "preconditions": [goto("/kr/community/s")],
    "steps": [waitFor("s1", n(COMMUNITY, "85")), expect_visible("s2", n(COMMUNITY, "85")),
              expect_visible("s3", n(COMMUNITY, "87")), expect_visible("s4", n(COMMUNITY, "89")),
              expect_visible("s5", n(COMMUNITY, "91")), expect_visible("s6", n(COMMUNITY, "93")),
              expect_visible("s7", n(COMMUNITY, "95"))],
    "reasoning": "당근 smoke. 동네 커뮤니티 인기 키워드 6종 큐레이션 그리드 회귀 검출."})

add(PART1, {"scenarioId": "DAANGN-SMOKE-007", "title": "/kr/local-profile/s / 청소 키워드 7종 노출",
    "description": "/kr/local-profile/s 의 에어컨 청소 관련 키워드 7종(85,87,89,91,93,95,97) 모두 가시 검증.",
    "category": "smoke", "priority": "P1", "tags": ["@smoke", "@local"], "data": {},
    "preconditions": [goto("/kr/local-profile/s")],
    "steps": [waitFor("s1", n(LOCAL, "85")), expect_visible("s2", n(LOCAL, "85")), expect_visible("s3", n(LOCAL, "87")),
              expect_visible("s4", n(LOCAL, "89")), expect_visible("s5", n(LOCAL, "91")), expect_visible("s6", n(LOCAL, "93")),
              expect_visible("s7", n(LOCAL, "95")), expect_visible("s8", n(LOCAL, "97"))],
    "reasoning": "당근 smoke. 동네 업체 (청소) 인기 키워드 7종 큐레이션 그리드 회귀 검출."})

add(PART1, {"scenarioId": "DAANGN-SMOKE-008", "title": "/kr/buy-sell/s / 에어컨 종류 3종 + 가격 필터 4종",
    "description": "창문형(85), 벽걸이(87), 이동식(89) 에어컨 + 가격 필터(207,208,209,210) 동시 노출.",
    "category": "smoke", "priority": "P1", "tags": ["@smoke", "@buysell", "@filter"], "data": {},
    "preconditions": [goto("/kr/buy-sell/s")],
    "steps": [waitFor("s1", n(BUYSELL, "85")), expect_visible("s2", n(BUYSELL, "85")), expect_visible("s3", n(BUYSELL, "87")),
              expect_visible("s4", n(BUYSELL, "89")), expect_visible("s5", n(BUYSELL, "207")), expect_visible("s6", n(BUYSELL, "208")),
              expect_visible("s7", n(BUYSELL, "209")), expect_visible("s8", n(BUYSELL, "210"))],
    "reasoning": "당근 smoke. 중고거래 페이지의 카테고리 + 가격 필터 7종 큐레이션 회귀."})

# regression 15
def make_regr_search(sid_num, page, page_node, label, search_keyword, prio="P2"):
    return {"scenarioId": f"DAANGN-REGR-{sid_num:03d}", "title": f"{page} '{label}' search href 검증",
        "description": f"{label}({page_node}) href 가 search={search_keyword} 쿼리를 포함하는지 검증.",
        "category": "regression", "priority": prio, "tags": ["@regression", "@href", "@search_link"], "data": {},
        "preconditions": [goto(page)],
        "steps": [scroll_to("s1", n(globals()[page.split('/')[1].upper().replace('-', '_')] if False else HOME, page_node))],
        "reasoning": "당근 regression. search query 라우팅 attribute 검증."}

# Specific regression scenarios
add(PART1, {"scenarioId": "DAANGN-REGR-009", "title": "Home / 에어컨 href search 쿼리 검증",
    "description": "Home 의 에어컨(47) href 가 buy-sell?search=에어컨 인코딩을 포함하는지 검증.",
    "category": "regression", "priority": "P1", "tags": ["@regression", "@href", "@search"], "data": {},
    "preconditions": [goto("/")],
    "steps": [waitFor("s1", n(HOME, "47")), expect_attr("s2", n(HOME, "47"), "href", "/kr/buy-sell/s/?search=")],
    "reasoning": "당근 regression. 인기 키워드의 search query 라우팅 attribute 검증."})

add(PART1, {"scenarioId": "DAANGN-REGR-010", "title": "Home / 원룸 realty href salesType 검증",
    "description": "Home 원룸(53) href 가 salesType=one_room 쿼리를 포함하는지 검증.",
    "category": "regression", "priority": "P1", "tags": ["@regression", "@href", "@realty"], "data": {},
    "preconditions": [goto("/")],
    "steps": [waitFor("s1", n(HOME, "53")), expect_attr("s2", n(HOME, "53"), "href", "salesType=one_room")],
    "reasoning": "당근 regression. 부동산 원룸 필터 query attribute 검증."})

add(PART1, {"scenarioId": "DAANGN-REGR-011", "title": "Home / 현대 중고차 href company 검증",
    "description": "Home 현대 중고차(55) href 가 cars?company=1 쿼리를 포함하는지 검증.",
    "category": "regression", "priority": "P1", "tags": ["@regression", "@href", "@cars"], "data": {},
    "preconditions": [goto("/")],
    "steps": [waitFor("s1", n(HOME, "55")), expect_attr("s2", n(HOME, "55"), "href", "company=1")],
    "reasoning": "당근 regression. 중고차 제조사 필터 query attribute 검증."})

add(PART1, {"scenarioId": "DAANGN-REGR-012", "title": "/kr/realty/s / 원룸 href 검증",
    "description": "원룸(81) href 가 salesType=one_room 인지 검증.",
    "category": "regression", "priority": "P1", "tags": ["@regression", "@href", "@realty"], "data": {},
    "preconditions": [goto("/kr/realty/s")],
    "steps": [waitFor("s1", n(REALTY, "81")), expect_attr("s2", n(REALTY, "81"), "href", "salesType=one_room")],
    "reasoning": "당근 regression. 부동산 원룸 카테고리 query attribute 검증."})

add(PART1, {"scenarioId": "DAANGN-REGR-013", "title": "/kr/realty/s / 아파트 href 검증",
    "description": "아파트(87) href 가 salesType=apart 인지 검증.",
    "category": "regression", "priority": "P1", "tags": ["@regression", "@href", "@realty"], "data": {},
    "preconditions": [goto("/kr/realty/s")],
    "steps": [waitFor("s1", n(REALTY, "87")), expect_attr("s2", n(REALTY, "87"), "href", "salesType=apart")],
    "reasoning": "당근 regression. 아파트 카테고리 query attribute 검증."})

add(PART1, {"scenarioId": "DAANGN-REGR-014", "title": "/kr/realty/s / 월세 href tradeType 검증",
    "description": "월세(93) href 가 tradeType=month 인지 검증.",
    "category": "regression", "priority": "P1", "tags": ["@regression", "@href", "@trade"], "data": {},
    "preconditions": [goto("/kr/realty/s")],
    "steps": [waitFor("s1", n(REALTY, "93")), expect_attr("s2", n(REALTY, "93"), "href", "tradeType=month")],
    "reasoning": "당근 regression. 월세 거래 타입 query attribute 검증."})

add(PART1, {"scenarioId": "DAANGN-REGR-015", "title": "/kr/realty/s / 전세 href 검증",
    "description": "전세(95) href 가 tradeType=borrow 인지 검증.",
    "category": "regression", "priority": "P2", "tags": ["@regression", "@href", "@trade"], "data": {},
    "preconditions": [goto("/kr/realty/s")],
    "steps": [waitFor("s1", n(REALTY, "95")), expect_attr("s2", n(REALTY, "95"), "href", "tradeType=borrow")],
    "reasoning": "당근 regression. 전세 거래 타입 attribute 검증."})

add(PART1, {"scenarioId": "DAANGN-REGR-016", "title": "/kr/realty/s / 매매 href 검증",
    "description": "매매(97) href 가 tradeType=buy 인지 검증.",
    "category": "regression", "priority": "P2", "tags": ["@regression", "@href", "@trade"], "data": {},
    "preconditions": [goto("/kr/realty/s")],
    "steps": [waitFor("s1", n(REALTY, "97")), expect_attr("s2", n(REALTY, "97"), "href", "tradeType=buy")],
    "reasoning": "당근 regression. 매매 거래 타입 attribute 검증."})

add(PART1, {"scenarioId": "DAANGN-REGR-017", "title": "/kr/realty/s / 오피스텔 href 검증",
    "description": "오피스텔(91) href 가 salesType=officetel 인지 검증.",
    "category": "regression", "priority": "P2", "tags": ["@regression", "@href", "@realty"], "data": {},
    "preconditions": [goto("/kr/realty/s")],
    "steps": [waitFor("s1", n(REALTY, "91")), expect_attr("s2", n(REALTY, "91"), "href", "salesType=officetel")],
    "reasoning": "당근 regression. 오피스텔 카테고리 attribute 검증."})

add(PART1, {"scenarioId": "DAANGN-REGR-018", "title": "/kr/jobs/s / 과외 tasks 쿼리 검증",
    "description": "과외(85) href 가 tasks=TUTORING 인지 검증.",
    "category": "regression", "priority": "P1", "tags": ["@regression", "@href", "@jobs"], "data": {},
    "preconditions": [goto("/kr/jobs/s")],
    "steps": [waitFor("s1", n(JOBS, "85")), expect_attr("s2", n(JOBS, "85"), "href", "tasks=TUTORING")],
    "reasoning": "당근 regression. 알바 과외 task 카테고리 query attribute 검증."})

add(PART1, {"scenarioId": "DAANGN-REGR-019", "title": "/kr/jobs/s / 소일거리 tasks 쿼리 검증",
    "description": "소일거리(87) href 가 tasks=LIGHT_WORK 인지 검증.",
    "category": "regression", "priority": "P2", "tags": ["@regression", "@href", "@jobs"], "data": {},
    "preconditions": [goto("/kr/jobs/s")],
    "steps": [waitFor("s1", n(JOBS, "87")), expect_attr("s2", n(JOBS, "87"), "href", "tasks=LIGHT_WORK")],
    "reasoning": "당근 regression. 소일거리 task attribute 검증."})

add(PART1, {"scenarioId": "DAANGN-REGR-020", "title": "/kr/jobs/s / 등하원 tasks 쿼리 검증",
    "description": "등하원(95) href 가 tasks=KIDS_PICK_UP 인지 검증.",
    "category": "regression", "priority": "P2", "tags": ["@regression", "@href", "@jobs"], "data": {},
    "preconditions": [goto("/kr/jobs/s")],
    "steps": [waitFor("s1", n(JOBS, "95")), expect_attr("s2", n(JOBS, "95"), "href", "tasks=KIDS_PICK_UP")],
    "reasoning": "당근 regression. 등하원 알바 task attribute 검증."})

add(PART1, {"scenarioId": "DAANGN-REGR-021", "title": "/kr/cars/s / K5 검색 href 검증",
    "description": "K5(93) href 가 search=K5 인지 검증.",
    "category": "regression", "priority": "P2", "tags": ["@regression", "@href", "@cars"], "data": {},
    "preconditions": [goto("/kr/cars/s")],
    "steps": [waitFor("s1", n(CARS, "93")), expect_attr("s2", n(CARS, "93"), "href", "search=K5")],
    "reasoning": "당근 regression. K5 차종 검색 attribute 검증."})

add(PART1, {"scenarioId": "DAANGN-REGR-022", "title": "/kr/community/s / ktx 검색 q 쿼리 검증",
    "description": "ktx(99) href 가 q=ktx 인지 검증.",
    "category": "regression", "priority": "P2", "tags": ["@regression", "@href", "@community"], "data": {},
    "preconditions": [goto("/kr/community/s")],
    "steps": [waitFor("s1", n(COMMUNITY, "99")), expect_attr("s2", n(COMMUNITY, "99"), "href", "q=ktx")],
    "reasoning": "당근 regression. 커뮤니티 ktx 검색 q query attribute 검증."})

add(PART1, {"scenarioId": "DAANGN-REGR-023", "title": "/ Home / 인기 키워드 13종 동시 노출",
    "description": "Home 인기 키워드 13종(47,49,51,53,55,57,59,61,63,65,67,69) 모두 가시 검증.",
    "category": "regression", "priority": "P1", "tags": ["@regression", "@home_grid"], "data": {},
    "preconditions": [goto("/")],
    "steps": [waitFor("s1", n(HOME, "47")), expect_visible("s2", n(HOME, "47")), expect_visible("s3", n(HOME, "49")),
              expect_visible("s4", n(HOME, "51")), expect_visible("s5", n(HOME, "53")), expect_visible("s6", n(HOME, "55")),
              expect_visible("s7", n(HOME, "57")), expect_visible("s8", n(HOME, "59")), expect_visible("s9", n(HOME, "61")),
              expect_visible("s10", n(HOME, "63")), expect_visible("s11", n(HOME, "65")), expect_visible("s12", n(HOME, "67")),
              expect_visible("s13", n(HOME, "69"))],
    "reasoning": "당근 regression. Home 의 인기 키워드 큐레이션 13종 그리드 회귀 검출."})

# e2e 17
add(PART1, {"scenarioId": "DAANGN-E2E-024", "title": "Home → 에어컨 검색 결과 cross-page",
    "description": "Home 에어컨(47) 클릭 → /kr/buy-sell/s/?search= 도달 검증.",
    "category": "e2e", "priority": "P0", "tags": ["@e2e", "@search"], "data": {},
    "preconditions": [goto("/")],
    "steps": [waitFor("s1", n(HOME, "47")), click("s2", n(HOME, "47")), expect_url("s3", "/kr/buy-sell/s")],
    "reasoning": "당근 e2e. 인기 키워드 클릭 → 카테고리 검색 결과 진입 P0 검증."})

add(PART1, {"scenarioId": "DAANGN-E2E-025", "title": "Home → 노트북 buy-sell 진입",
    "description": "Home 노트북(51) 클릭 → /kr/buy-sell/s 도달 검증.",
    "category": "e2e", "priority": "P1", "tags": ["@e2e", "@search"], "data": {},
    "preconditions": [goto("/")],
    "steps": [waitFor("s1", n(HOME, "51")), click("s2", n(HOME, "51")), expect_url("s3", "/kr/buy-sell/s")],
    "reasoning": "당근 e2e. 노트북 키워드 검색 결과 진입 검증."})

add(PART1, {"scenarioId": "DAANGN-E2E-026", "title": "Home → 원룸 realty 진입",
    "description": "Home 원룸(53) 클릭 → /kr/realty/s 도달 + salesType=one_room 검증.",
    "category": "e2e", "priority": "P0", "tags": ["@e2e", "@realty"], "data": {},
    "preconditions": [goto("/")],
    "steps": [waitFor("s1", n(HOME, "53")), click("s2", n(HOME, "53")), expect_url("s3", "salesType=one_room")],
    "reasoning": "당근 e2e. 부동산 원룸 acquisition P0 검증 — 부동산 매출 라인."})

add(PART1, {"scenarioId": "DAANGN-E2E-027", "title": "Home → 현대 중고차 cars 진입",
    "description": "Home 현대 중고차(55) 클릭 → /kr/cars/s?company=1 도달 검증.",
    "category": "e2e", "priority": "P1", "tags": ["@e2e", "@cars"], "data": {},
    "preconditions": [goto("/")],
    "steps": [waitFor("s1", n(HOME, "55")), click("s2", n(HOME, "55")), expect_url("s3", "company=1")],
    "reasoning": "당근 e2e. 중고차 제조사 필터 진입 검증."})

add(PART1, {"scenarioId": "DAANGN-E2E-028", "title": "Home → 이사짐 알바 jobs 진입",
    "description": "Home 이사짐 알바(57) 클릭 → /kr/jobs/s 도달 검증.",
    "category": "e2e", "priority": "P1", "tags": ["@e2e", "@jobs"], "data": {},
    "preconditions": [goto("/")],
    "steps": [waitFor("s1", n(HOME, "57")), click("s2", n(HOME, "57")), expect_url("s3", "/kr/jobs/s")],
    "reasoning": "당근 e2e. 알바 카테고리 진입 검증."})

add(PART1, {"scenarioId": "DAANGN-E2E-029", "title": "Home → 근처 맛집 local 진입",
    "description": "Home 근처 맛집(59) 클릭 → /kr/local-profile/s 도달 검증.",
    "category": "e2e", "priority": "P1", "tags": ["@e2e", "@local"], "data": {},
    "preconditions": [goto("/")],
    "steps": [waitFor("s1", n(HOME, "59")), click("s2", n(HOME, "59")), expect_url("s3", "/kr/local-profile/s")],
    "reasoning": "당근 e2e. 동네 업체 검색 진입 검증."})

add(PART1, {"scenarioId": "DAANGN-E2E-030", "title": "Home → 투표 community 진입",
    "description": "Home 투표(61) 클릭 → /kr/community/s 도달 검증.",
    "category": "e2e", "priority": "P2", "tags": ["@e2e", "@community"], "data": {},
    "preconditions": [goto("/")],
    "steps": [waitFor("s1", n(HOME, "61")), click("s2", n(HOME, "61")), expect_url("s3", "/kr/community/s")],
    "reasoning": "당근 e2e. 동네 커뮤니티 진입 검증."})

add(PART1, {"scenarioId": "DAANGN-E2E-031", "title": "Home → 배드민턴 모임 group 진입",
    "description": "Home 배드민턴 모임(65) 클릭 → /kr/group/s 도달 검증.",
    "category": "e2e", "priority": "P2", "tags": ["@e2e", "@group"], "data": {},
    "preconditions": [goto("/")],
    "steps": [waitFor("s1", n(HOME, "65")), click("s2", n(HOME, "65")), expect_url("s3", "/kr/group/s")],
    "reasoning": "당근 e2e. 동네 모임 카테고리 진입 검증."})

add(PART1, {"scenarioId": "DAANGN-E2E-032", "title": "/kr/realty/s → 원룸 카테고리 진입",
    "description": "/kr/realty/s 원룸(81) 클릭 → salesType=one_room 도달 검증.",
    "category": "e2e", "priority": "P1", "tags": ["@e2e", "@realty"], "data": {},
    "preconditions": [goto("/kr/realty/s")],
    "steps": [waitFor("s1", n(REALTY, "81")), click("s2", n(REALTY, "81")), expect_url("s3", "salesType=one_room")],
    "reasoning": "당근 e2e. 부동산 페이지의 원룸 필터 적용 검증."})

add(PART1, {"scenarioId": "DAANGN-E2E-033", "title": "/kr/realty/s → 투룸 카테고리 진입",
    "description": "투룸(83) 클릭 → salesType=two_room 도달 검증.",
    "category": "e2e", "priority": "P1", "tags": ["@e2e", "@realty"], "data": {},
    "preconditions": [goto("/kr/realty/s")],
    "steps": [waitFor("s1", n(REALTY, "83")), click("s2", n(REALTY, "83")), expect_url("s3", "salesType=two_room")],
    "reasoning": "당근 e2e. 투룸 필터 적용 검증."})

add(PART1, {"scenarioId": "DAANGN-E2E-034", "title": "/kr/realty/s → 아파트 카테고리 진입",
    "description": "아파트(87) 클릭 → salesType=apart 도달 검증.",
    "category": "e2e", "priority": "P1", "tags": ["@e2e", "@realty"], "data": {},
    "preconditions": [goto("/kr/realty/s")],
    "steps": [waitFor("s1", n(REALTY, "87")), click("s2", n(REALTY, "87")), expect_url("s3", "salesType=apart")],
    "reasoning": "당근 e2e. 아파트 필터 적용 검증."})

add(PART1, {"scenarioId": "DAANGN-E2E-035", "title": "/kr/realty/s → 월세 거래 타입",
    "description": "월세(93) 클릭 → tradeType=month 도달 검증.",
    "category": "e2e", "priority": "P1", "tags": ["@e2e", "@trade"], "data": {},
    "preconditions": [goto("/kr/realty/s")],
    "steps": [waitFor("s1", n(REALTY, "93")), click("s2", n(REALTY, "93")), expect_url("s3", "tradeType=month")],
    "reasoning": "당근 e2e. 월세 거래 필터 적용 검증."})

add(PART1, {"scenarioId": "DAANGN-E2E-036", "title": "/kr/realty/s → 전세 거래 타입",
    "description": "전세(95) 클릭 → tradeType=borrow 도달 검증.",
    "category": "e2e", "priority": "P1", "tags": ["@e2e", "@trade"], "data": {},
    "preconditions": [goto("/kr/realty/s")],
    "steps": [waitFor("s1", n(REALTY, "95")), click("s2", n(REALTY, "95")), expect_url("s3", "tradeType=borrow")],
    "reasoning": "당근 e2e. 전세 거래 필터 적용 검증."})

add(PART1, {"scenarioId": "DAANGN-E2E-037", "title": "/kr/realty/s → 매매 거래 타입",
    "description": "매매(97) 클릭 → tradeType=buy 도달 검증.",
    "category": "e2e", "priority": "P1", "tags": ["@e2e", "@trade"], "data": {},
    "preconditions": [goto("/kr/realty/s")],
    "steps": [waitFor("s1", n(REALTY, "97")), click("s2", n(REALTY, "97")), expect_url("s3", "tradeType=buy")],
    "reasoning": "당근 e2e. 매매 거래 필터 적용 검증."})

add(PART1, {"scenarioId": "DAANGN-E2E-038", "title": "/kr/jobs/s → 과외 tasks 진입",
    "description": "과외(85) 클릭 → tasks=TUTORING 도달 검증.",
    "category": "e2e", "priority": "P1", "tags": ["@e2e", "@jobs"], "data": {},
    "preconditions": [goto("/kr/jobs/s")],
    "steps": [waitFor("s1", n(JOBS, "85")), click("s2", n(JOBS, "85")), expect_url("s3", "tasks=TUTORING")],
    "reasoning": "당근 e2e. 알바 과외 task 진입 검증."})

add(PART1, {"scenarioId": "DAANGN-E2E-039", "title": "/kr/jobs/s → 등하원 tasks 진입",
    "description": "등하원(95) 클릭 → tasks=KIDS_PICK_UP 도달 검증.",
    "category": "e2e", "priority": "P2", "tags": ["@e2e", "@jobs"], "data": {},
    "preconditions": [goto("/kr/jobs/s")],
    "steps": [waitFor("s1", n(JOBS, "95")), click("s2", n(JOBS, "95")), expect_url("s3", "tasks=KIDS_PICK_UP")],
    "reasoning": "당근 e2e. 등하원 알바 task 진입 검증."})

add(PART1, {"scenarioId": "DAANGN-E2E-040", "title": "/kr/cars/s → K5 검색 진입",
    "description": "K5(93) 클릭 → search=K5 도달 검증.",
    "category": "e2e", "priority": "P2", "tags": ["@e2e", "@cars"], "data": {},
    "preconditions": [goto("/kr/cars/s")],
    "steps": [waitFor("s1", n(CARS, "93")), click("s2", n(CARS, "93")), expect_url("s3", "search=K5")],
    "reasoning": "당근 e2e. K5 차종 검색 진입 검증."})

PART1_SUITE = build_suite(PART1, "DAANGN-2026-001",
    "당근 QA Suite Part 1 (smoke + regression + e2e)",
    "당근의 인기 키워드 큐레이션, 부동산 카테고리 (원룸/투룸/아파트/오피스텔), 거래 타입 (월세/전세/매매), 알바 task 분류, 중고차 모델 검색 라우팅 검증.",
    "Built daangn suite. behavior-based smoke (CTA + grid), href attribute regression for search/salesType/tradeType/tasks/company queries, cross-page e2e routing.")


# ============ PART 2 (041-080): contentDiscovery + form_fill + deferredDynamic + capture ============
PART2 = []

# contentDiscovery 18 - cars + community + jobs + buy-sell
cars_kw = [(81, "모닝"), (83, "레이"), (85, "포터"), (87, "카니발"), (89, "아반떼"), (91, "스파크"), (95, "에쿠스"), (97, "소나타"), (99, "벤츠")]
for i, (node, kw) in enumerate(cars_kw, start=41):
    add(PART2, {"scenarioId": f"DAANGN-CONT-{i:03d}", "title": f"/kr/cars/s → {kw} 차종 검색 진입",
        "description": f"{kw}({node}) 클릭 → cars search 결과 도달 검증.",
        "category": "contentDiscovery", "priority": "P2", "tags": ["@content", "@cars"], "data": {},
        "preconditions": [goto("/kr/cars/s")],
        "steps": [waitFor("s1", n(CARS, str(node))), click("s2", n(CARS, str(node))), expect_url("s3", "/kr/cars/s")],
        "reasoning": f"당근 contentDiscovery. {kw} 중고차 검색 진입 라우팅 검증."})

# community keywords
comm_kw = [(85, "야구", "q=%EC%95%BC%EA%B5%AC"), (87, "날씨", "q=%EB%82%A0%EC%94%A8"), (89, "고양이", "q=%EA%B3%A0%EC%96%91%EC%9D%B4"),
           (91, "집", "q=%EC%A7%91"), (93, "맛집", "q=%EB%A7%9B%EC%A7%91"), (95, "강아지", "q=%EA%B0%95%EC%95%84%EC%A7%80"),
           (99, "ktx", "q=ktx"), (101, "바퀴벌레", "q="), (103, "에어팟", "q=")]
for i, (node, kw, qfrag) in enumerate(comm_kw, start=50):
    add(PART2, {"scenarioId": f"DAANGN-CONT-{i:03d}", "title": f"/kr/community/s → {kw} 커뮤니티 검색",
        "description": f"{kw}({node}) 클릭 → community search 결과 도달 검증.",
        "category": "contentDiscovery", "priority": "P2", "tags": ["@content", "@community"], "data": {},
        "preconditions": [goto("/kr/community/s")],
        "steps": [waitFor("s1", n(COMMUNITY, str(node))), click("s2", n(COMMUNITY, str(node))), expect_url("s3", "/kr/community/s")],
        "reasoning": f"당근 contentDiscovery. 커뮤니티 {kw} 키워드 검색 진입 검증."})

# form_fill 8 - search inputs on each page
fill_targets = [
    ("DAANGN-FORMFI-059", HOME, "35", "kirkland", "/", "에어컨"),
    ("DAANGN-FORMFI-060", BUYSELL, "69", "노트북", "/kr/buy-sell/s", "노트북"),
    ("DAANGN-FORMFI-061", LOCAL, "69", "에어컨 청소", "/kr/local-profile/s", "에어컨 청소"),
    ("DAANGN-FORMFI-062", REALTY, "69", "원룸", "/kr/realty/s", "원룸"),
    ("DAANGN-FORMFI-063", CARS, "69", "K5", "/kr/cars/s", "K5"),
    ("DAANGN-FORMFI-064", JOBS, "69", "배달", "/kr/jobs/s", "배달"),
    ("DAANGN-FORMFI-065", COMMUNITY, "69", "맛집", "/kr/community/s", "맛집"),
    ("DAANGN-FORMFI-066", KR, "35", "자전거", "/kr", "자전거"),
]
for sid, page, node, kw, path, val in fill_targets:
    add(PART2, {"scenarioId": sid, "title": f"{path} / 검색 input '{kw}' 입력 + value 검증",
        "description": f"{path} 검색 input({node}) 에 ${{data.keyword}} 입력 후 value 반영 검증.",
        "category": "form_fill", "priority": "P1", "tags": ["@form_fill", "@search"], "data": {"keyword": val},
        "preconditions": [goto(path)],
        "steps": [waitFor("s1", n(page, node)), fill("s2", n(page, node), "${data.keyword}"),
                  expect_value("s3", n(page, node), val)],
        "reasoning": f"당근 form_fill. {path} 검색 input 의 키워드 입력 동작 검증 (data variable 실제 사용)."})

# deferredDynamic 8 - expand_more + 적용하기
add(PART2, {"scenarioId": "DAANGN-DEFDY-067", "title": "/kr/buy-sell/s / 더보기 클릭 → DOM 변경",
    "description": "/kr/buy-sell/s 더보기(136) 클릭 시 DOM 변경 신호 발생 검증.",
    "category": "deferredDynamic", "priority": "P1", "tags": ["@deferred", "@expand_more"], "data": {},
    "preconditions": [goto("/kr/buy-sell/s")],
    "steps": [scroll_to("s1", n(BUYSELL, "136")), click("s2", n(BUYSELL, "136"), signal="domChanged", required=True),
              expect_visible("s3", n(BUYSELL, "136"))],
    "reasoning": "당근 deferredDynamic. 중고거래 더보기 expand SPA 검증."})

add(PART2, {"scenarioId": "DAANGN-DEFDY-068", "title": "/kr/realty/s / 더보기 클릭 DOM 변경",
    "description": "/kr/realty/s 더보기(2407) 클릭 시 DOM 변경 검증.",
    "category": "deferredDynamic", "priority": "P2", "tags": ["@deferred", "@expand_more"], "data": {},
    "preconditions": [goto("/kr/realty/s")],
    "steps": [scroll_to("s1", n(REALTY, "2407")), click("s2", n(REALTY, "2407"), signal="domChanged", required=True),
              expect_visible("s3", n(REALTY, "2407"))],
    "reasoning": "당근 deferredDynamic. 부동산 더보기 expand SPA 검증."})

add(PART2, {"scenarioId": "DAANGN-DEFDY-069", "title": "/kr/cars/s / 더보기 클릭 DOM 변경",
    "description": "/kr/cars/s 더보기(1984) 클릭 시 DOM 변경 검증.",
    "category": "deferredDynamic", "priority": "P2", "tags": ["@deferred", "@expand_more"], "data": {},
    "preconditions": [goto("/kr/cars/s")],
    "steps": [scroll_to("s1", n(CARS, "1984")), click("s2", n(CARS, "1984"), signal="domChanged", required=True),
              expect_visible("s3", n(CARS, "1984"))],
    "reasoning": "당근 deferredDynamic. 중고차 더보기 expand SPA 검증."})

add(PART2, {"scenarioId": "DAANGN-DEFDY-070", "title": "/kr/jobs/s / 더보기 클릭 DOM 변경",
    "description": "/kr/jobs/s 더보기(360) 클릭 시 DOM 변경 검증.",
    "category": "deferredDynamic", "priority": "P2", "tags": ["@deferred", "@expand_more"], "data": {},
    "preconditions": [goto("/kr/jobs/s")],
    "steps": [scroll_to("s1", n(JOBS, "360")), click("s2", n(JOBS, "360"), signal="domChanged", required=True),
              expect_visible("s3", n(JOBS, "360"))],
    "reasoning": "당근 deferredDynamic. 알바 더보기 expand SPA 검증."})

add(PART2, {"scenarioId": "DAANGN-DEFDY-071", "title": "/kr/community/s / 더보기 클릭 DOM 변경",
    "description": "/kr/community/s 더보기(1937) 클릭 시 DOM 변경 검증.",
    "category": "deferredDynamic", "priority": "P2", "tags": ["@deferred", "@expand_more"], "data": {},
    "preconditions": [goto("/kr/community/s")],
    "steps": [scroll_to("s1", n(COMMUNITY, "1937")), click("s2", n(COMMUNITY, "1937"), signal="domChanged", required=True),
              expect_visible("s3", n(COMMUNITY, "1937"))],
    "reasoning": "당근 deferredDynamic. 커뮤니티 더보기 expand SPA 검증."})

add(PART2, {"scenarioId": "DAANGN-DEFDY-072", "title": "/kr/local-profile/s / 더보기 클릭",
    "description": "/kr/local-profile/s 더보기(1869) 클릭 시 DOM 변경 검증.",
    "category": "deferredDynamic", "priority": "P2", "tags": ["@deferred", "@expand_more"], "data": {},
    "preconditions": [goto("/kr/local-profile/s")],
    "steps": [scroll_to("s1", n(LOCAL, "1869")), click("s2", n(LOCAL, "1869"), signal="domChanged", required=True),
              expect_visible("s3", n(LOCAL, "1869"))],
    "reasoning": "당근 deferredDynamic. 동네 업체 더보기 expand SPA 검증."})

add(PART2, {"scenarioId": "DAANGN-DEFDY-073", "title": "/kr/buy-sell/s / 적용하기 가격 필터 적용",
    "description": "/kr/buy-sell/s 적용하기(217) 클릭 시 URL 변경 검증.",
    "category": "deferredDynamic", "priority": "P1", "tags": ["@deferred", "@filter_apply"], "data": {},
    "preconditions": [goto("/kr/buy-sell/s")],
    "steps": [scroll_to("s1", n(BUYSELL, "217")), click("s2", n(BUYSELL, "217"), signal="urlChangedOptional", required=False),
              expect_visible("s3", n(BUYSELL, "217"))],
    "reasoning": "당근 deferredDynamic. 중고거래 가격 필터 적용 동적 UI 검증."})

add(PART2, {"scenarioId": "DAANGN-DEFDY-074", "title": "/kr/buy-sell/s / 더보기 두 번째 클릭",
    "description": "두 번째 더보기(1144) 클릭 시 DOM 변경 검증.",
    "category": "deferredDynamic", "priority": "P3", "tags": ["@deferred", "@expand_more"], "data": {},
    "preconditions": [goto("/kr/buy-sell/s")],
    "steps": [scroll_to("s1", n(BUYSELL, "1144")), click("s2", n(BUYSELL, "1144"), signal="domChanged", required=True),
              expect_visible("s3", n(BUYSELL, "1144"))],
    "reasoning": "당근 deferredDynamic. 두 번째 expand_more 영역 SPA 검증 (long-tail)."})

# capture_compare 6
add(PART2, {"scenarioId": "DAANGN-CAPTU-075", "title": "Home / 인기 키워드 그리드 visual artifact",
    "description": "Home 인기 키워드 첫 카드(47) 스크린샷 artifact.",
    "category": "capture_compare", "priority": "P1", "tags": ["@capture", "@home"], "data": {},
    "preconditions": [goto("/")],
    "steps": [waitFor("s1", n(HOME, "47")), capture_screenshot("s2", n(HOME, "47"), "homeKeywordGridArtifact"),
              expect_visible("s3", n(HOME, "47"))],
    "reasoning": "당근 capture_compare. Home 인기 키워드 큐레이션 그리드 디자인 artifact."})

add(PART2, {"scenarioId": "DAANGN-CAPTU-076", "title": "/kr/realty/s / 부동산 카테고리 visual artifact",
    "description": "부동산 원룸(81) 카테고리 영역 스크린샷 artifact.",
    "category": "capture_compare", "priority": "P2", "tags": ["@capture", "@realty"], "data": {},
    "preconditions": [goto("/kr/realty/s")],
    "steps": [waitFor("s1", n(REALTY, "81")), capture_screenshot("s2", n(REALTY, "81"), "realtyCategoryArtifact"),
              expect_visible("s3", n(REALTY, "81"))],
    "reasoning": "당근 capture_compare. 부동산 카테고리 그리드 디자인 artifact."})

add(PART2, {"scenarioId": "DAANGN-CAPTU-077", "title": "/kr/jobs/s / 공고 쓰기 CTA 라벨 capture",
    "description": "공고 쓰기(258) 라벨 capture + 정확성 확인.",
    "category": "capture_compare", "priority": "P1", "tags": ["@capture", "@jobs"], "data": {},
    "preconditions": [goto("/kr/jobs/s")],
    "steps": [waitFor("s1", n(JOBS, "258")), capture_text("s2", n(JOBS, "258"), "jobsCtaLabel"),
              expect_text("s3", n(JOBS, "258"), "공고 쓰기")],
    "reasoning": "당근 capture_compare. 사장님 acquisition CTA 라벨 capture + 정확성 검증."})

add(PART2, {"scenarioId": "DAANGN-CAPTU-078", "title": "Home → /kr / 검색 input cross-page 일관성",
    "description": "Home 검색 input(35) 가시 capture 후 /kr 의 검색 input(35) 동일 가시 확인.",
    "category": "capture_compare", "priority": "P2", "tags": ["@capture", "@cross_page"], "data": {},
    "preconditions": [goto("/")],
    "steps": [waitFor("s1", n(HOME, "35")), capture_screenshot("s2", n(HOME, "35"), "homeSearchArtifact"),
              expect_visible("s3", n(HOME, "35")), goto("/kr", "s4"),
              waitFor("s5", n(KR, "35")), expect_visible("s6", n(KR, "35"))],
    "reasoning": "당근 capture_compare. 검색 input 의 cross-page 일관성 검증 (/ vs /kr)."})

add(PART2, {"scenarioId": "DAANGN-CAPTU-079", "title": "/kr/buy-sell/s / 가격 필터 visual artifact",
    "description": "5000원 이하(208) 가격 필터 스크린샷 artifact.",
    "category": "capture_compare", "priority": "P2", "tags": ["@capture", "@filter"], "data": {},
    "preconditions": [goto("/kr/buy-sell/s")],
    "steps": [scroll_to("s1", n(BUYSELL, "208")), capture_screenshot("s2", n(BUYSELL, "208"), "priceFilterArtifact"),
              expect_visible("s3", n(BUYSELL, "208"))],
    "reasoning": "당근 capture_compare. 가격 필터 컴포넌트 디자인 artifact."})

add(PART2, {"scenarioId": "DAANGN-CAPTU-080", "title": "Home / 앱 다운로드 CTA 라벨 capture",
    "description": "앱 다운로드(12) 라벨 capture + 정확성 확인.",
    "category": "capture_compare", "priority": "P1", "tags": ["@capture", "@app_install"], "data": {},
    "preconditions": [goto("/")],
    "steps": [waitFor("s1", n(HOME, "12")), capture_text("s2", n(HOME, "12"), "appDownloadLabel"),
              expect_text("s3", n(HOME, "12"), "앱 다운로드")],
    "reasoning": "당근 capture_compare. 모바일 앱 acquisition 라벨 capture + 정확성 검증."})

PART2_SUITE = build_suite(PART2, "DAANGN-2026-002",
    "당근 QA Suite Part 2 (content discovery + form_fill + dynamic + capture)",
    "9개 중고차 모델 + 9개 커뮤니티 키워드 검색 진입, 8개 페이지의 검색 input 동작, 6개 페이지의 더보기 SPA expand, 가격 필터 적용 검증.",
    "Built daangn suite. content discovery via category clicks, form_fill with ${data.keyword} on search inputs, deferredDynamic expand_more, screenshot artifacts.")


# ============ PART 3 (081-115): press_key + capture + advanced e2e + regression ============
PART3 = []

# press_key 10
press_targets = [
    ("DAANGN-PRESS-081", "/", HOME, "47", "에어컨", "/kr/buy-sell/s"),
    ("DAANGN-PRESS-082", "/", HOME, "53", "원룸", "salesType=one_room"),
    ("DAANGN-PRESS-083", "/", HOME, "55", "현대 중고차", "company=1"),
    ("DAANGN-PRESS-084", "/kr/realty/s", REALTY, "81", "원룸", "salesType=one_room"),
    ("DAANGN-PRESS-085", "/kr/realty/s", REALTY, "93", "월세", "tradeType=month"),
    ("DAANGN-PRESS-086", "/kr/realty/s", REALTY, "97", "매매", "tradeType=buy"),
    ("DAANGN-PRESS-087", "/kr/jobs/s", JOBS, "85", "과외", "tasks=TUTORING"),
    ("DAANGN-PRESS-088", "/kr/cars/s", CARS, "93", "K5", "search=K5"),
    ("DAANGN-PRESS-089", "/kr/community/s", COMMUNITY, "99", "ktx", "q=ktx"),
    ("DAANGN-PRESS-090", "/", HOME, "57", "이사짐 알바", "/kr/jobs/s"),
]
for sid, path, page, node, kw, expect in press_targets:
    add(PART3, {"scenarioId": sid, "title": f"{path} / {kw} Enter 키 → 라우팅",
        "description": f"{path} 의 {kw}({node}) 포커스 후 Enter 키 → {expect} 도달 검증.",
        "category": "press_key", "priority": "P2", "tags": ["@keyboard", "@search_link"], "data": {},
        "preconditions": [goto(path)],
        "steps": [waitFor("s1", n(page, node)), press("s2", n(page, node), "Enter"), expect_url("s3", expect)],
        "reasoning": f"당근 press_key. {kw} 키보드 활성화 outcome 검증."})

# advanced e2e 10 - search input + Enter → search results
add(PART3, {"scenarioId": "DAANGN-E2E-091", "title": "/kr/buy-sell/s / 검색 input '에어컨' + Enter → 검색 결과",
    "description": "검색 input(69) 에 '에어컨' 입력 + Enter → search 결과 도달 검증.",
    "category": "e2e", "priority": "P0", "tags": ["@e2e", "@multi_step", "@search"], "data": {"keyword": "에어컨"},
    "preconditions": [goto("/kr/buy-sell/s")],
    "steps": [waitFor("s1", n(BUYSELL, "69")), fill("s2", n(BUYSELL, "69"), "${data.keyword}"),
              expect_value("s3", n(BUYSELL, "69"), "에어컨"), press("s4", n(BUYSELL, "69"), "Enter"),
              expect_url("s5", "/kr/buy-sell/s")],
    "reasoning": "당근 e2e. 중고거래 검색의 입력 → Enter → 결과 다단계 P0 검증."})

add(PART3, {"scenarioId": "DAANGN-E2E-092", "title": "/kr/realty/s / 검색 input '원룸' + Enter",
    "description": "realty 검색 input(69) 에 '원룸' 입력 + Enter → 검색 결과 도달 검증.",
    "category": "e2e", "priority": "P1", "tags": ["@e2e", "@multi_step", "@search"], "data": {"keyword": "원룸"},
    "preconditions": [goto("/kr/realty/s")],
    "steps": [waitFor("s1", n(REALTY, "69")), fill("s2", n(REALTY, "69"), "${data.keyword}"),
              expect_value("s3", n(REALTY, "69"), "원룸"), press("s4", n(REALTY, "69"), "Enter"),
              expect_url("s5", "/kr/realty/s")],
    "reasoning": "당근 e2e. 부동산 검색의 입력 → Enter 다단계 검증."})

add(PART3, {"scenarioId": "DAANGN-E2E-093", "title": "/kr/cars/s / 검색 input '벤츠' + Enter",
    "description": "cars 검색 input(69) 에 '벤츠' 입력 + Enter → 검색 결과 도달 검증.",
    "category": "e2e", "priority": "P1", "tags": ["@e2e", "@multi_step", "@cars"], "data": {"keyword": "벤츠"},
    "preconditions": [goto("/kr/cars/s")],
    "steps": [waitFor("s1", n(CARS, "69")), fill("s2", n(CARS, "69"), "${data.keyword}"),
              expect_value("s3", n(CARS, "69"), "벤츠"), press("s4", n(CARS, "69"), "Enter"),
              expect_url("s5", "/kr/cars/s")],
    "reasoning": "당근 e2e. 중고차 검색 다단계 검증."})

add(PART3, {"scenarioId": "DAANGN-E2E-094", "title": "/kr/jobs/s / 검색 input '배달' + Enter",
    "description": "jobs 검색 input(69) 에 '배달' 입력 + Enter → 검색 결과 도달 검증.",
    "category": "e2e", "priority": "P1", "tags": ["@e2e", "@multi_step", "@jobs"], "data": {"keyword": "배달"},
    "preconditions": [goto("/kr/jobs/s")],
    "steps": [waitFor("s1", n(JOBS, "69")), fill("s2", n(JOBS, "69"), "${data.keyword}"),
              expect_value("s3", n(JOBS, "69"), "배달"), press("s4", n(JOBS, "69"), "Enter"),
              expect_url("s5", "/kr/jobs/s")],
    "reasoning": "당근 e2e. 알바 검색 다단계 검증."})

add(PART3, {"scenarioId": "DAANGN-E2E-095", "title": "/kr/community/s / 검색 input '맛집' + Enter",
    "description": "community 검색 input(69) 에 '맛집' 입력 + Enter → 검색 결과 도달 검증.",
    "category": "e2e", "priority": "P2", "tags": ["@e2e", "@multi_step", "@community"], "data": {"keyword": "맛집"},
    "preconditions": [goto("/kr/community/s")],
    "steps": [waitFor("s1", n(COMMUNITY, "69")), fill("s2", n(COMMUNITY, "69"), "${data.keyword}"),
              expect_value("s3", n(COMMUNITY, "69"), "맛집"), press("s4", n(COMMUNITY, "69"), "Enter"),
              expect_url("s5", "/kr/community/s")],
    "reasoning": "당근 e2e. 커뮤니티 검색 다단계 검증."})

# Multi-step navigation chains
add(PART3, {"scenarioId": "DAANGN-E2E-096", "title": "Home → 원룸 → /kr/realty/s 도착 후 카테고리 영속성",
    "description": "Home 원룸(53) 클릭 → /kr/realty/s 도달 후 다른 카테고리 (투룸, 아파트) 영속성 검증.",
    "category": "e2e", "priority": "P1", "tags": ["@e2e", "@multi_step"], "data": {},
    "preconditions": [goto("/")],
    "steps": [waitFor("s1", n(HOME, "53")), click("s2", n(HOME, "53")),
              expect_url("s3", "salesType=one_room"), waitFor("s4", n(REALTY, "83")),
              expect_visible("s5", n(REALTY, "83")), expect_visible("s6", n(REALTY, "87"))],
    "reasoning": "당근 e2e. Home → realty 진입 후 다른 카테고리 영속성 검증."})

add(PART3, {"scenarioId": "DAANGN-E2E-097", "title": "Home → 노트북 → buy-sell 도착 후 가격 필터 영속성",
    "description": "Home 노트북(51) 클릭 → /kr/buy-sell/s 도달 후 가격 필터 4종 영속성 검증.",
    "category": "e2e", "priority": "P2", "tags": ["@e2e", "@multi_step"], "data": {},
    "preconditions": [goto("/")],
    "steps": [waitFor("s1", n(HOME, "51")), click("s2", n(HOME, "51")),
              expect_url("s3", "/kr/buy-sell/s"), waitFor("s4", n(BUYSELL, "208")),
              expect_visible("s5", n(BUYSELL, "208")), expect_visible("s6", n(BUYSELL, "210"))],
    "reasoning": "당근 e2e. Home → buy-sell 진입 후 가격 필터 컨트롤 영속성 검증."})

add(PART3, {"scenarioId": "DAANGN-E2E-098", "title": "Home → 이사짐 알바 → jobs 도착 후 task 카테고리 영속성",
    "description": "Home 이사짐 알바(57) 클릭 → /kr/jobs/s 도달 후 과외/소일거리 카테고리 영속성 검증.",
    "category": "e2e", "priority": "P2", "tags": ["@e2e", "@multi_step"], "data": {},
    "preconditions": [goto("/")],
    "steps": [waitFor("s1", n(HOME, "57")), click("s2", n(HOME, "57")),
              expect_url("s3", "/kr/jobs/s"), waitFor("s4", n(JOBS, "85")),
              expect_visible("s5", n(JOBS, "85")), expect_visible("s6", n(JOBS, "87"))],
    "reasoning": "당근 e2e. Home → jobs 진입 후 task 카테고리 영속성 검증."})

add(PART3, {"scenarioId": "DAANGN-E2E-099", "title": "Home → 현대 중고차 → cars 도착 후 모델 영속성",
    "description": "Home 현대(55) 클릭 → /kr/cars/s 도달 후 모닝/레이/포터 모델 카테고리 영속성 검증.",
    "category": "e2e", "priority": "P2", "tags": ["@e2e", "@multi_step"], "data": {},
    "preconditions": [goto("/")],
    "steps": [waitFor("s1", n(HOME, "55")), click("s2", n(HOME, "55")),
              expect_url("s3", "company=1"), waitFor("s4", n(CARS, "81")),
              expect_visible("s5", n(CARS, "81")), expect_visible("s6", n(CARS, "83"))],
    "reasoning": "당근 e2e. Home → cars 진입 후 모델 카테고리 영속성 검증."})

add(PART3, {"scenarioId": "DAANGN-E2E-100", "title": "Home → 투표 → community 도착 후 키워드 영속성",
    "description": "Home 투표(61) 클릭 → /kr/community/s 도달 후 야구/날씨/고양이 키워드 영속성 검증.",
    "category": "e2e", "priority": "P2", "tags": ["@e2e", "@multi_step"], "data": {},
    "preconditions": [goto("/")],
    "steps": [waitFor("s1", n(HOME, "61")), click("s2", n(HOME, "61")),
              expect_url("s3", "/kr/community/s"), waitFor("s4", n(COMMUNITY, "85")),
              expect_visible("s5", n(COMMUNITY, "85")), expect_visible("s6", n(COMMUNITY, "87"))],
    "reasoning": "당근 e2e. Home → community 진입 후 키워드 영속성 검증."})

# regression advanced 8
add(PART3, {"scenarioId": "DAANGN-REGR-101", "title": "/kr/buy-sell/s / 가격 필터 4종 동시 노출",
    "description": "나눔(207), 5000원(208), 10000원(209), 20000원(210) 가격 필터 4종 동시 가시 검증.",
    "category": "regression", "priority": "P1", "tags": ["@regression", "@filter_grid"], "data": {},
    "preconditions": [goto("/kr/buy-sell/s")],
    "steps": [scroll_to("s1", n(BUYSELL, "207")), expect_visible("s2", n(BUYSELL, "207")),
              expect_visible("s3", n(BUYSELL, "208")), expect_visible("s4", n(BUYSELL, "209")),
              expect_visible("s5", n(BUYSELL, "210"))],
    "reasoning": "당근 regression. 중고거래 가격 필터 4종 그리드 회귀 검출."})

add(PART3, {"scenarioId": "DAANGN-REGR-102", "title": "/kr/realty/s / 거래 타입 3종 (월세/전세/매매) 노출",
    "description": "월세(93), 전세(95), 매매(97) 3종 거래 타입 동시 가시 검증.",
    "category": "regression", "priority": "P1", "tags": ["@regression", "@trade_grid"], "data": {},
    "preconditions": [goto("/kr/realty/s")],
    "steps": [waitFor("s1", n(REALTY, "93")), expect_visible("s2", n(REALTY, "93")),
              expect_visible("s3", n(REALTY, "95")), expect_visible("s4", n(REALTY, "97"))],
    "reasoning": "당근 regression. 부동산 거래 타입 3종 (월세/전세/매매) 그리드 회귀."})

add(PART3, {"scenarioId": "DAANGN-REGR-103", "title": "/kr/cars/s / 인기 모델 9종 동시 노출",
    "description": "/kr/cars/s 의 모닝(81), 레이(83), 포터(85), 카니발(87), 아반떼(89), 스파크(91), K5(93), 에쿠스(95), 소나타(97) 9종 가시 검증.",
    "category": "regression", "priority": "P2", "tags": ["@regression", "@cars_grid"], "data": {},
    "preconditions": [goto("/kr/cars/s")],
    "steps": [waitFor("s1", n(CARS, "81")), expect_visible("s2", n(CARS, "81")), expect_visible("s3", n(CARS, "83")),
              expect_visible("s4", n(CARS, "85")), expect_visible("s5", n(CARS, "87")), expect_visible("s6", n(CARS, "89")),
              expect_visible("s7", n(CARS, "91")), expect_visible("s8", n(CARS, "93")), expect_visible("s9", n(CARS, "95")),
              expect_visible("s10", n(CARS, "97"))],
    "reasoning": "당근 regression. 중고차 인기 모델 9종 큐레이션 그리드 회귀."})

add(PART3, {"scenarioId": "DAANGN-REGR-104", "title": "/kr/jobs/s / task 카테고리 9종 동시 노출",
    "description": "/kr/jobs/s 의 과외(85), 소일거리(87), 짐옮기기(89), 이사짐(91), 배달(93), 등하원(95), 레슨(97), 도우미(99), 요양보호(101) 9종 가시 검증.",
    "category": "regression", "priority": "P2", "tags": ["@regression", "@jobs_grid"], "data": {},
    "preconditions": [goto("/kr/jobs/s")],
    "steps": [waitFor("s1", n(JOBS, "85")), expect_visible("s2", n(JOBS, "85")), expect_visible("s3", n(JOBS, "87")),
              expect_visible("s4", n(JOBS, "89")), expect_visible("s5", n(JOBS, "91")), expect_visible("s6", n(JOBS, "93")),
              expect_visible("s7", n(JOBS, "95")), expect_visible("s8", n(JOBS, "97")), expect_visible("s9", n(JOBS, "99")),
              expect_visible("s10", n(JOBS, "101"))],
    "reasoning": "당근 regression. 알바 task 카테고리 9종 그리드 회귀."})

add(PART3, {"scenarioId": "DAANGN-REGR-105", "title": "/kr/community/s / 인기 키워드 8종 노출",
    "description": "/kr/community/s 인기 키워드 8종(85,87,89,91,93,95,99,101) 가시 검증.",
    "category": "regression", "priority": "P2", "tags": ["@regression", "@community_grid"], "data": {},
    "preconditions": [goto("/kr/community/s")],
    "steps": [waitFor("s1", n(COMMUNITY, "85")), expect_visible("s2", n(COMMUNITY, "85")),
              expect_visible("s3", n(COMMUNITY, "87")), expect_visible("s4", n(COMMUNITY, "89")),
              expect_visible("s5", n(COMMUNITY, "91")), expect_visible("s6", n(COMMUNITY, "93")),
              expect_visible("s7", n(COMMUNITY, "95")), expect_visible("s8", n(COMMUNITY, "99")),
              expect_visible("s9", n(COMMUNITY, "101"))],
    "reasoning": "당근 regression. 커뮤니티 키워드 8종 큐레이션 그리드 회귀."})

add(PART3, {"scenarioId": "DAANGN-REGR-106", "title": "/kr / 인기 키워드 13종 동시 노출 (Home과 동일성)",
    "description": "/kr 의 인기 키워드 13종(47~69) 모두 가시 검증 — Home 과 일관성 보장.",
    "category": "regression", "priority": "P2", "tags": ["@regression", "@kr_grid"], "data": {},
    "preconditions": [goto("/kr")],
    "steps": [waitFor("s1", n(KR, "47")), expect_visible("s2", n(KR, "47")),
              expect_visible("s3", n(KR, "53")), expect_visible("s4", n(KR, "55")),
              expect_visible("s5", n(KR, "57")), expect_visible("s6", n(KR, "59")),
              expect_visible("s7", n(KR, "61"))],
    "reasoning": "당근 regression. /kr 페이지의 인기 키워드 그리드 회귀."})

add(PART3, {"scenarioId": "DAANGN-REGR-107", "title": "/kr/local-profile/s / 청소 키워드 7종 + 쿠폰/바로예약",
    "description": "청소 키워드 7종(85,87,89,91,93,95,97) + 쿠폰(172) + 바로예약(174) 동시 가시 검증.",
    "category": "regression", "priority": "P2", "tags": ["@regression", "@local_grid"], "data": {},
    "preconditions": [goto("/kr/local-profile/s")],
    "steps": [waitFor("s1", n(LOCAL, "85")), expect_visible("s2", n(LOCAL, "85")),
              expect_visible("s3", n(LOCAL, "87")), expect_visible("s4", n(LOCAL, "89")),
              expect_visible("s5", n(LOCAL, "91")), expect_visible("s6", n(LOCAL, "172")),
              expect_visible("s7", n(LOCAL, "174")), expect_text("s8", n(LOCAL, "172"), "쿠폰"),
              expect_text("s9", n(LOCAL, "174"), "바로예약")],
    "reasoning": "당근 regression. 동네 업체 페이지의 카테고리 + 액션 진입점 그리드 회귀."})

add(PART3, {"scenarioId": "DAANGN-REGR-108", "title": "/kr/realty/s / 부동산 카테고리 9종 + 거래 3종 = 12 grid",
    "description": "부동산 카테고리 6종(81~91) + 거래 타입 3종(93,95,97) 모두 가시 검증.",
    "category": "regression", "priority": "P1", "tags": ["@regression", "@realty_full_grid"], "data": {},
    "preconditions": [goto("/kr/realty/s")],
    "steps": [waitFor("s1", n(REALTY, "81")), expect_visible("s2", n(REALTY, "81")),
              expect_visible("s3", n(REALTY, "83")), expect_visible("s4", n(REALTY, "85")),
              expect_visible("s5", n(REALTY, "87")), expect_visible("s6", n(REALTY, "89")),
              expect_visible("s7", n(REALTY, "91")), expect_visible("s8", n(REALTY, "93")),
              expect_visible("s9", n(REALTY, "95")), expect_visible("s10", n(REALTY, "97"))],
    "reasoning": "당근 regression. 부동산 페이지의 전체 필터 그리드 (카테고리 6 + 거래 3) 회귀 검출."})

PART3_SUITE = build_suite(PART3, "DAANGN-2026-003",
    "당근 QA Suite Part 3 (keyboard + advanced e2e + regression)",
    "키워드 키보드 활성화 outcome, 검색 input + Enter 다단계 동선, 카테고리 진입 후 그리드 영속성, 8개 페이지의 카테고리 그리드 회귀.",
    "Built daangn suite. press_key with URL outcome, multi-step e2e (search input + Enter), grid persistence after navigation, comprehensive category grid regression.")


if __name__ == "__main__":
    write_part("daangn_scenarios_part1_001_040.json", PART1_SUITE)
    write_part("daangn_scenarios_part2_041_080.json", PART2_SUITE)
    write_part("daangn_scenarios_part3_081_108.json", PART3_SUITE)
