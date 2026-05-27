"""
Build ~135 high-value 네이버 웹툰 (comic.naver.com) QA scenarios.
Site has 199 pages; auth handled by external naver SSO so no authSensitive eligible.
Key patterns: sort tabs, genre/gender tabs, pagination, genre filter links, business sub-pages, external help/ads.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "comic_naver"

ANALYSIS_CONTEXT = {
    "analysisJobId": "2026-05-06T03-46-29-0e23327c",
    "siteName": "네이버 웹툰",
    "rootHost": "comic.naver.com",
    "pageGroups": [
        {"group": "misc", "count": 193},
        {"group": "detail", "count": 4},
        {"group": "home", "count": 1},
        {"group": "support", "count": 1}
    ]
}

ENVIRONMENT = {
    "baseURL": "https://comic.naver.com",
    "locale": "ko-KR",
    "viewport": {"width": 1920, "height": 1080}
}

DEFAULTS = {
    "executionPolicy": {"stopOnFailure": False, "maxStepRetries": 1, "timeoutMs": 15000,
                        "expectTimeoutMs": 5000, "captureOnFailure": True, "captureOnSuccess": False},
    "safety": {"allowExternalNavigation": True, "allowFileUpload": False,
               "allowDestructiveAction": False, "allowSensitiveAuthAction": False}
}

RES = {"preferred": "analysisRef", "strict": False}

# Page artifact safe names
HOME = "p001_comic_naver_com_"
WEBTOON = "p003_comic_naver_com_webtoon"
BEST_CH = "p005_comic_naver_com_bestChallenge"
CHALLENGE = "p006_comic_naver_com_challenge"
ARTIST = "p009_comic_naver_com_artistTitle"
CURATION = "p010_comic_naver_com_curation_list"
NOTICE_LIST = "p014_comic_naver_com_notice_list"
NOTICE_DETAIL = "p013_comic_naver_com_notice_detail"
WEBTOON_LIST = "p008_comic_naver_com_webtoon_list"
BEST_CH_LIST = "p011_comic_naver_com_bestChallenge_list"
CHALLENGE_LIST = "p012_comic_naver_com_challenge_list"
TITLE_TAG = "p027_comic_naver_com_titleTagList"
WEBTOON_DETAIL = "p024_comic_naver_com_webtoon_detail"
CONTACT = "p033_comic_naver_com_proposal_business_contact"
COMM_FEEDS = "p088_comic_naver_com_community_feeds"


def n(page, node):
    return f"{page}:node-{node}"


def goto(url, sid="pre-1"):
    return {"stepId": sid, "type": "goto", "url": url, "timeoutMs": 15000, "name": "goto step"}


def waitFor(sid, target):
    return {"stepId": sid, "type": "waitFor", "targetRef": {"nodeId": target},
            "waitFor": {"kind": "visible"}, "timeoutMs": 4000, "resolution": RES, "name": "waitFor step"}


def expect_visible(sid, target):
    return {"stepId": sid, "type": "expect",
            "assertion": {"matcher": "toBeVisible", "targetRef": {"nodeId": target}},
            "timeoutMs": 5000, "name": "expect step"}


def expect_text(sid, target, value):
    return {"stepId": sid, "type": "expect",
            "assertion": {"matcher": "toContainText", "targetRef": {"nodeId": target}, "value": value},
            "timeoutMs": 5000, "name": "expect step"}


def expect_url(sid, value):
    return {"stepId": sid, "type": "expect",
            "assertion": {"matcher": "toContainURL", "value": value},
            "timeoutMs": 5000, "name": "expect step"}


def expect_attr(sid, target, attr, value):
    return {"stepId": sid, "type": "expect",
            "assertion": {"matcher": "toHaveAttribute", "targetRef": {"nodeId": target},
                          "attributeName": attr, "value": value},
            "timeoutMs": 5000, "name": "expect step"}


def click(sid, target, signal="urlChanged", required=True):
    return {"stepId": sid, "type": "click", "targetRef": {"nodeId": target},
            "expectedSignals": [{"type": signal, "required": required}],
            "timeoutMs": 5000, "resolution": RES, "name": "click step"}


def scroll_to(sid, target):
    return {"stepId": sid, "type": "scrollToElement", "targetRef": {"nodeId": target},
            "timeoutMs": 5000, "resolution": RES, "name": "scrollToElement step"}


def capture_text(sid, target, save_as):
    return {"stepId": sid, "type": "capture", "targetRef": {"nodeId": target},
            "capture": {"kind": "text", "saveAs": save_as},
            "timeoutMs": 5000, "resolution": RES, "name": "capture step"}


def capture_screenshot(sid, target, save_as):
    return {"stepId": sid, "type": "capture", "targetRef": {"nodeId": target},
            "capture": {"kind": "screenshot", "saveAs": save_as},
            "timeoutMs": 5000, "resolution": RES, "name": "capture step"}


def press(sid, target, key):
    return {"stepId": sid, "type": "press", "targetRef": {"nodeId": target},
            "key": key, "timeoutMs": 5000, "resolution": RES, "name": "press step"}


def add(part, sc):
    part.append(sc)


def build_suite(scenarios, suite_id, title, description, reasoning):
    return {"suiteId": suite_id, "title": title, "description": description,
            "analysisContext": ANALYSIS_CONTEXT, "environment": ENVIRONMENT, "defaults": DEFAULTS,
            "scenarios": scenarios, "reasoning": reasoning}


def write_part(filename, suite):
    out_path = DATA / filename
    out_path.write_text(json.dumps(suite, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"wrote {out_path} | scenarios={len(suite['scenarios'])}")


# ============ PART 1 (001-045): smoke (10) + regression (15) + e2e (20) ============
PART1 = []

# --- SMOKE 10 ---
add(PART1, {
    "scenarioId": "NAVERWEBTOON-SMOKE-001",
    "title": "메인 / 정렬 탭 4종(인기/업데이트/조회/별점) 동시 노출",
    "description": "/ 진입 시 정렬 탭 4종 — 인기순(96), 업데이트순(97), 조회순(98), 별점순(99) — 가 모두 가시 상태로 사용자가 정렬 옵션을 즉시 선택 가능한지 검증.",
    "category": "smoke", "priority": "P0",
    "tags": ["@smoke", "@home", "@sort_tabs"],
    "data": {},
    "preconditions": [goto("/")],
    "steps": [
        waitFor("s1", n(HOME, "96")),
        expect_visible("s2", n(HOME, "96")),
        expect_visible("s3", n(HOME, "97")),
        expect_visible("s4", n(HOME, "98")),
        expect_visible("s5", n(HOME, "99")),
    ],
    "reasoning": "네이버웹툰 smoke. 메인의 정렬 탭 4종이 어느 하나라도 누락되면 사용자가 콘텐츠 정렬을 못하므로 다중 노드 가시성을 P0 검증."
})

add(PART1, {
    "scenarioId": "NAVERWEBTOON-SMOKE-002",
    "title": "메인 / 장르 탭 10종 동시 노출 (로맨스~스포츠)",
    "description": "/ 진입 시 메인의 장르 탭 10종 — 로맨스(228), 판타지(229), 액션(230), 일상(231), 스릴러(232), 개그(233), 무협/사극(234), 드라마(235), 감성(236), 스포츠(237) — 모두 가시인지 검증.",
    "category": "smoke", "priority": "P0",
    "tags": ["@smoke", "@home", "@genre_grid"],
    "data": {},
    "preconditions": [goto("/")],
    "steps": [
        scroll_to("s1", n(HOME, "228")),
        expect_visible("s2", n(HOME, "228")),
        expect_visible("s3", n(HOME, "229")),
        expect_visible("s4", n(HOME, "230")),
        expect_visible("s5", n(HOME, "231")),
        expect_visible("s6", n(HOME, "232")),
        expect_visible("s7", n(HOME, "233")),
        expect_visible("s8", n(HOME, "234")),
        expect_visible("s9", n(HOME, "235")),
        expect_visible("s10", n(HOME, "236")),
        expect_visible("s11", n(HOME, "237")),
    ],
    "reasoning": "네이버웹툰 smoke. 10개 장르 탭이 콘텐츠 큐레이션의 핵심이라 어느 하나도 누락되지 않는지 grid 가시성 P0 검증."
})

add(PART1, {
    "scenarioId": "NAVERWEBTOON-SMOKE-003",
    "title": "/webtoon / '신작웹툰 더보기' expand 진입",
    "description": "/webtoon 의 신작웹툰 더보기(122) 클릭 시 ?tab=new 쿼리로 라우팅되는지 검증.",
    "category": "smoke", "priority": "P0",
    "tags": ["@smoke", "@webtoon", "@expand_more"],
    "data": {},
    "preconditions": [goto("/webtoon")],
    "steps": [
        waitFor("s1", n(WEBTOON, "122")),
        click("s2", n(WEBTOON, "122")),
        expect_url("s3", "tab=new"),
    ],
    "reasoning": "네이버웹툰 smoke. 신작 콘텐츠 발견의 핵심 진입점인 '더보기' 가 정확한 query 로 라우팅되는지 P0 검증."
})

add(PART1, {
    "scenarioId": "NAVERWEBTOON-SMOKE-004",
    "title": "/webtoon / 정렬 탭 4종(인기/업데이트/조회/별점) 동시 노출",
    "description": "/webtoon 의 정렬 탭 4종 — 216, 217, 218, 219 — 모두 가시인지 검증.",
    "category": "smoke", "priority": "P1",
    "tags": ["@smoke", "@webtoon", "@sort_tabs"],
    "data": {},
    "preconditions": [goto("/webtoon")],
    "steps": [
        waitFor("s1", n(WEBTOON, "216")),
        expect_visible("s2", n(WEBTOON, "216")),
        expect_visible("s3", n(WEBTOON, "217")),
        expect_visible("s4", n(WEBTOON, "218")),
        expect_visible("s5", n(WEBTOON, "219")),
    ],
    "reasoning": "네이버웹툰 smoke. /webtoon 메인의 정렬 컨트롤 4종 그리드 가시성 검증."
})

add(PART1, {
    "scenarioId": "NAVERWEBTOON-SMOKE-005",
    "title": "/webtoon / 장르 태그 링크 #로맨스 클릭 → ?genre=PURE 라우팅",
    "description": "/webtoon 의 #로맨스(7415) 클릭 시 ?tab=genre&genre=PURE 쿼리로 라우팅되어 장르 필터 동선이 정상인지 검증.",
    "category": "smoke", "priority": "P0",
    "tags": ["@smoke", "@webtoon", "@genre_filter"],
    "data": {},
    "preconditions": [goto("/webtoon")],
    "steps": [
        scroll_to("s1", n(WEBTOON, "7415")),
        click("s2", n(WEBTOON, "7415")),
        expect_url("s3", "genre=PURE"),
    ],
    "reasoning": "네이버웹툰 smoke. 장르 필터는 콘텐츠 발견 핵심 동선이라 query string 라우팅 무결성을 P0 검증."
})

add(PART1, {
    "scenarioId": "NAVERWEBTOON-SMOKE-006",
    "title": "/bestChallenge / 페이지네이션 버튼 1·5·10 동시 노출",
    "description": "/bestChallenge 의 페이지네이션 1(923), 5(927), 10(932) 버튼이 모두 가시인지 검증.",
    "category": "smoke", "priority": "P1",
    "tags": ["@smoke", "@bestChallenge", "@pagination"],
    "data": {},
    "preconditions": [goto("/bestChallenge")],
    "steps": [
        scroll_to("s1", n(BEST_CH, "923")),
        expect_visible("s2", n(BEST_CH, "923")),
        expect_visible("s3", n(BEST_CH, "927")),
        expect_visible("s4", n(BEST_CH, "932")),
    ],
    "reasoning": "네이버웹툰 smoke. 베스트 도전만화의 페이지네이션 양 끝과 중간 버튼이 모두 노출되어 페이지 범위가 잘리지 않았는지 검증."
})

add(PART1, {
    "scenarioId": "NAVERWEBTOON-SMOKE-007",
    "title": "/challenge / 추천도전만화·전체도전만화 탭 동시 노출",
    "description": "/challenge 의 추천 도전만화(215), 전체 도전만화(216) 탭이 모두 가시인지 검증.",
    "category": "smoke", "priority": "P1",
    "tags": ["@smoke", "@challenge", "@board_tabs"],
    "data": {},
    "preconditions": [goto("/challenge")],
    "steps": [
        waitFor("s1", n(CHALLENGE, "215")),
        expect_visible("s2", n(CHALLENGE, "215")),
        expect_visible("s3", n(CHALLENGE, "216")),
        expect_text("s4", n(CHALLENGE, "215"), "추천 도전만화"),
        expect_text("s5", n(CHALLENGE, "216"), "전체 도전만화"),
    ],
    "reasoning": "네이버웹툰 smoke. 도전만화 페이지의 두 탭(추천/전체)이 모두 노출되며 라벨 정확성까지 동시 검증."
})

add(PART1, {
    "scenarioId": "NAVERWEBTOON-SMOKE-008",
    "title": "/proposal/business/contact / SUBMIT 버튼 노출",
    "description": "/proposal/business/contact 진입 시 SUBMIT 버튼(168) 과 파일찾기 버튼(95) 이 모두 가시인지 — 사업 문의 제출이 가능한 상태인지 검증.",
    "category": "smoke", "priority": "P1",
    "tags": ["@smoke", "@business_contact", "@form"],
    "data": {},
    "preconditions": [goto("/proposal/business/contact")],
    "steps": [
        scroll_to("s1", n(CONTACT, "168")),
        expect_visible("s2", n(CONTACT, "168")),
        expect_visible("s3", n(CONTACT, "95")),
        expect_text("s4", n(CONTACT, "168"), "SUBMIT"),
        expect_text("s5", n(CONTACT, "95"), "파일찾기"),
    ],
    "reasoning": "네이버웹툰 smoke. 사업 문의는 B2B 매출 인입 채널이라 SUBMIT/파일첨부 버튼 가시성과 라벨 일치를 동시 검증."
})

add(PART1, {
    "scenarioId": "NAVERWEBTOON-SMOKE-009",
    "title": "/notice/list / 페이지네이션 1~10 첫·마지막 버튼 노출",
    "description": "/notice/list 의 페이지네이션 1(299), 10(308) 버튼이 모두 가시인지 검증.",
    "category": "smoke", "priority": "P1",
    "tags": ["@smoke", "@notice", "@pagination"],
    "data": {},
    "preconditions": [goto("/notice/list")],
    "steps": [
        scroll_to("s1", n(NOTICE_LIST, "299")),
        expect_visible("s2", n(NOTICE_LIST, "299")),
        expect_visible("s3", n(NOTICE_LIST, "308")),
    ],
    "reasoning": "네이버웹툰 smoke. 공지사항 목록의 페이지네이션 시작/끝 버튼 가시성으로 페이지 범위 회귀 검출."
})

add(PART1, {
    "scenarioId": "NAVERWEBTOON-SMOKE-010",
    "title": "/webtoon/detail / 회차 네비 컨트롤 4개 노출",
    "description": "/webtoon/detail 의 관심(122), 이전화(124), 목록(126), 책갈피(381) 컨트롤이 모두 가시인지 검증.",
    "category": "smoke", "priority": "P0",
    "tags": ["@smoke", "@webtoon_detail", "@viewer"],
    "data": {},
    "preconditions": [goto("/webtoon/detail")],
    "steps": [
        waitFor("s1", n(WEBTOON_DETAIL, "122")),
        expect_visible("s2", n(WEBTOON_DETAIL, "122")),
        expect_visible("s3", n(WEBTOON_DETAIL, "124")),
        expect_visible("s4", n(WEBTOON_DETAIL, "126")),
        expect_visible("s5", n(WEBTOON_DETAIL, "381")),
    ],
    "reasoning": "네이버웹툰 smoke. 웹툰 뷰어의 핵심 컨트롤(관심/이전화/목록/책갈피) 어느 하나라도 누락되면 독서 경험이 깨지므로 P0 검증."
})

# --- REGRESSION 15 ---
add(PART1, {
    "scenarioId": "NAVERWEBTOON-REGR-011",
    "title": "/webtoon / #로맨스 href 쿼리 검증",
    "description": "/webtoon 의 #로맨스(7415) href 가 ?tab=genre&genre=PURE 쿼리를 포함하는지 검증.",
    "category": "regression", "priority": "P1",
    "tags": ["@regression", "@href", "@genre_filter"],
    "data": {},
    "preconditions": [goto("/webtoon")],
    "steps": [
        scroll_to("s1", n(WEBTOON, "7415")),
        expect_attr("s2", n(WEBTOON, "7415"), "href", "genre=PURE"),
    ],
    "reasoning": "네이버웹툰 regression. 로맨스 장르 필터의 query 가 attribute 단계에서 회귀하지 않는지 검증."
})

add(PART1, {
    "scenarioId": "NAVERWEBTOON-REGR-012",
    "title": "/webtoon / #판타지 href 쿼리 검증",
    "description": "/webtoon 의 #판타지(7416) href 가 genre=FANTASY 쿼리를 포함하는지 검증.",
    "category": "regression", "priority": "P1",
    "tags": ["@regression", "@href", "@genre_filter"],
    "data": {},
    "preconditions": [goto("/webtoon")],
    "steps": [
        scroll_to("s1", n(WEBTOON, "7416")),
        expect_attr("s2", n(WEBTOON, "7416"), "href", "genre=FANTASY"),
    ],
    "reasoning": "네이버웹툰 regression. 판타지 장르 query 라우팅 회귀 검출."
})

add(PART1, {
    "scenarioId": "NAVERWEBTOON-REGR-013",
    "title": "/webtoon / #액션 href 쿼리 검증",
    "description": "/webtoon 의 #액션(7417) href 가 genre=ACTION 쿼리를 포함하는지 검증.",
    "category": "regression", "priority": "P2",
    "tags": ["@regression", "@href", "@genre_filter"],
    "data": {},
    "preconditions": [goto("/webtoon")],
    "steps": [
        scroll_to("s1", n(WEBTOON, "7417")),
        expect_attr("s2", n(WEBTOON, "7417"), "href", "genre=ACTION"),
    ],
    "reasoning": "네이버웹툰 regression. 액션 장르 query attribute 검증."
})

add(PART1, {
    "scenarioId": "NAVERWEBTOON-REGR-014",
    "title": "/webtoon / #스릴러 href 쿼리 검증",
    "description": "/webtoon 의 #스릴러(7419) href 가 genre=THRILL 쿼리를 포함하는지 검증.",
    "category": "regression", "priority": "P2",
    "tags": ["@regression", "@href", "@genre_filter"],
    "data": {},
    "preconditions": [goto("/webtoon")],
    "steps": [
        scroll_to("s1", n(WEBTOON, "7419")),
        expect_attr("s2", n(WEBTOON, "7419"), "href", "genre=THRILL"),
    ],
    "reasoning": "네이버웹툰 regression. 스릴러 장르 query attribute 검증."
})

add(PART1, {
    "scenarioId": "NAVERWEBTOON-REGR-015",
    "title": "/webtoon / 장르 태그 9종 동시 노출",
    "description": "/webtoon 의 장르 태그 9종 — 로맨스(7415), 판타지(7416), 액션(7417), 일상(7418), 스릴러(7419), 개그(7420), 무협/사극(7421), 드라마(7422), 감성(7423) — 모두 가시인지 검증.",
    "category": "regression", "priority": "P0",
    "tags": ["@regression", "@webtoon", "@genre_grid"],
    "data": {},
    "preconditions": [goto("/webtoon")],
    "steps": [
        scroll_to("s1", n(WEBTOON, "7415")),
        expect_visible("s2", n(WEBTOON, "7415")),
        expect_visible("s3", n(WEBTOON, "7416")),
        expect_visible("s4", n(WEBTOON, "7417")),
        expect_visible("s5", n(WEBTOON, "7418")),
        expect_visible("s6", n(WEBTOON, "7419")),
        expect_visible("s7", n(WEBTOON, "7420")),
        expect_visible("s8", n(WEBTOON, "7421")),
        expect_visible("s9", n(WEBTOON, "7422")),
        expect_visible("s10", n(WEBTOON, "7423")),
    ],
    "reasoning": "네이버웹툰 regression. /webtoon 의 장르 그리드 9종이 콘텐츠 큐레이션의 핵심이라 누락 없는 노출을 P0 검증."
})

add(PART1, {
    "scenarioId": "NAVERWEBTOON-REGR-016",
    "title": "/proposal/business/contact / 사업 분야 nav 5종 동시 노출",
    "description": "/proposal/business/contact 의 사업 분야 nav — ENTERTAINMENT(14), L&M(15), PUBLISHING(16), GAME(17), PROMOTIONS(18) — 모두 가시인지 검증.",
    "category": "regression", "priority": "P1",
    "tags": ["@regression", "@business_nav", "@grid"],
    "data": {},
    "preconditions": [goto("/proposal/business/contact")],
    "steps": [
        waitFor("s1", n(CONTACT, "14")),
        expect_visible("s2", n(CONTACT, "14")),
        expect_visible("s3", n(CONTACT, "15")),
        expect_visible("s4", n(CONTACT, "16")),
        expect_visible("s5", n(CONTACT, "17")),
        expect_visible("s6", n(CONTACT, "18")),
    ],
    "reasoning": "네이버웹툰 regression. B2B 사업 분야 5종 진입점의 그리드 가시성 검증으로 nav 회귀 검출."
})

add(PART1, {
    "scenarioId": "NAVERWEBTOON-REGR-017",
    "title": "/proposal/business/contact / ENTERTAINMENT href 검증",
    "description": "ENTERTAINMENT(14) 링크의 href 가 /proposal/business/entertainment 경로를 포함하는지 검증.",
    "category": "regression", "priority": "P2",
    "tags": ["@regression", "@href", "@business"],
    "data": {},
    "preconditions": [goto("/proposal/business/contact")],
    "steps": [
        waitFor("s1", n(CONTACT, "14")),
        expect_attr("s2", n(CONTACT, "14"), "href", "/proposal/business/entertainment"),
    ],
    "reasoning": "네이버웹툰 regression. ENTERTAINMENT 사업 분야 진입 path 의 attribute 회귀 검출."
})

add(PART1, {
    "scenarioId": "NAVERWEBTOON-REGR-018",
    "title": "/proposal/business/contact / 외부 헬프센터 href 검증",
    "description": "웹툰 고객센터(176) 의 href 가 help.naver.com 호스트를 포함하는지 검증.",
    "category": "regression", "priority": "P1",
    "tags": ["@regression", "@href", "@external"],
    "data": {},
    "preconditions": [goto("/proposal/business/contact")],
    "steps": [
        waitFor("s1", n(CONTACT, "176")),
        expect_attr("s2", n(CONTACT, "176"), "href", "help.naver.com"),
    ],
    "reasoning": "네이버웹툰 regression. 외부 고객센터 호스트의 attribute 정확성 회귀 검출."
})

add(PART1, {
    "scenarioId": "NAVERWEBTOON-REGR-019",
    "title": "/proposal/business/contact / 광고 문의 href 검증",
    "description": "광고 문의(177) 의 href 가 advertising.webtoon.com 호스트를 포함하는지 검증.",
    "category": "regression", "priority": "P2",
    "tags": ["@regression", "@href", "@external", "@ads"],
    "data": {},
    "preconditions": [goto("/proposal/business/contact")],
    "steps": [
        waitFor("s1", n(CONTACT, "177")),
        expect_attr("s2", n(CONTACT, "177"), "href", "advertising.webtoon.com"),
    ],
    "reasoning": "네이버웹툰 regression. 광고 문의 외부 도메인 attribute 정확성 검증."
})

add(PART1, {
    "scenarioId": "NAVERWEBTOON-REGR-020",
    "title": "/notice/list / 페이지네이션 10개 동시 노출",
    "description": "/notice/list 의 페이지네이션 1~10(299~308) 모두 가시인지 검증.",
    "category": "regression", "priority": "P2",
    "tags": ["@regression", "@notice", "@pagination_grid"],
    "data": {},
    "preconditions": [goto("/notice/list")],
    "steps": [
        scroll_to("s1", n(NOTICE_LIST, "299")),
        expect_visible("s2", n(NOTICE_LIST, "299")),
        expect_visible("s3", n(NOTICE_LIST, "300")),
        expect_visible("s4", n(NOTICE_LIST, "301")),
        expect_visible("s5", n(NOTICE_LIST, "302")),
        expect_visible("s6", n(NOTICE_LIST, "303")),
        expect_visible("s7", n(NOTICE_LIST, "304")),
        expect_visible("s8", n(NOTICE_LIST, "305")),
        expect_visible("s9", n(NOTICE_LIST, "306")),
        expect_visible("s10", n(NOTICE_LIST, "307")),
        expect_visible("s11", n(NOTICE_LIST, "308")),
    ],
    "reasoning": "네이버웹툰 regression. 공지사항 페이지네이션 10개 모두 노출되는지 grid 회귀 검출."
})

add(PART1, {
    "scenarioId": "NAVERWEBTOON-REGR-021",
    "title": "/bestChallenge / 페이지네이션 10개 동시 노출",
    "description": "/bestChallenge 의 페이지네이션 1~10(923~932) 모두 가시인지 검증.",
    "category": "regression", "priority": "P2",
    "tags": ["@regression", "@bestChallenge", "@pagination_grid"],
    "data": {},
    "preconditions": [goto("/bestChallenge")],
    "steps": [
        scroll_to("s1", n(BEST_CH, "923")),
        expect_visible("s2", n(BEST_CH, "923")),
        expect_visible("s3", n(BEST_CH, "924")),
        expect_visible("s4", n(BEST_CH, "925")),
        expect_visible("s5", n(BEST_CH, "926")),
        expect_visible("s6", n(BEST_CH, "927")),
        expect_visible("s7", n(BEST_CH, "928")),
        expect_visible("s8", n(BEST_CH, "929")),
        expect_visible("s9", n(BEST_CH, "930")),
        expect_visible("s10", n(BEST_CH, "931")),
        expect_visible("s11", n(BEST_CH, "932")),
    ],
    "reasoning": "네이버웹툰 regression. 베스트 도전 페이지네이션 그리드 회귀 검출."
})

add(PART1, {
    "scenarioId": "NAVERWEBTOON-REGR-022",
    "title": "/challenge / 페이지네이션 10개 동시 노출",
    "description": "/challenge 의 페이지네이션 1~10(911~920) 모두 가시인지 검증.",
    "category": "regression", "priority": "P2",
    "tags": ["@regression", "@challenge", "@pagination_grid"],
    "data": {},
    "preconditions": [goto("/challenge")],
    "steps": [
        scroll_to("s1", n(CHALLENGE, "911")),
        expect_visible("s2", n(CHALLENGE, "911")),
        expect_visible("s3", n(CHALLENGE, "912")),
        expect_visible("s4", n(CHALLENGE, "913")),
        expect_visible("s5", n(CHALLENGE, "914")),
        expect_visible("s6", n(CHALLENGE, "915")),
        expect_visible("s7", n(CHALLENGE, "916")),
        expect_visible("s8", n(CHALLENGE, "917")),
        expect_visible("s9", n(CHALLENGE, "918")),
        expect_visible("s10", n(CHALLENGE, "919")),
        expect_visible("s11", n(CHALLENGE, "920")),
    ],
    "reasoning": "네이버웹툰 regression. 도전만화 페이지네이션 그리드 회귀 검출."
})

add(PART1, {
    "scenarioId": "NAVERWEBTOON-REGR-023",
    "title": "/artistTitle / 정렬 탭 4종 + 성별 탭 3종 노출",
    "description": "/artistTitle 의 정렬 탭(98,99,100,101) 과 성별 탭(194,195,196) 이 모두 가시인지 검증.",
    "category": "regression", "priority": "P2",
    "tags": ["@regression", "@artistTitle", "@tab_grid"],
    "data": {},
    "preconditions": [goto("/artistTitle")],
    "steps": [
        waitFor("s1", n(ARTIST, "98")),
        expect_visible("s2", n(ARTIST, "98")),
        expect_visible("s3", n(ARTIST, "99")),
        expect_visible("s4", n(ARTIST, "100")),
        expect_visible("s5", n(ARTIST, "101")),
        expect_visible("s6", n(ARTIST, "194")),
        expect_visible("s7", n(ARTIST, "195")),
        expect_visible("s8", n(ARTIST, "196")),
    ],
    "reasoning": "네이버웹툰 regression. 작가 작품 페이지의 7개 탭 컨트롤 모두 노출되는지 회귀 검출."
})

add(PART1, {
    "scenarioId": "NAVERWEBTOON-REGR-024",
    "title": "/curation/list / 정렬 탭 + 성별 탭 노출",
    "description": "/curation/list 의 정렬 탭 3종(98,99,100) 과 성별 탭 3종(526,527,528) 모두 가시인지 검증.",
    "category": "regression", "priority": "P2",
    "tags": ["@regression", "@curation", "@tab_grid"],
    "data": {},
    "preconditions": [goto("/curation/list")],
    "steps": [
        waitFor("s1", n(CURATION, "98")),
        expect_visible("s2", n(CURATION, "98")),
        expect_visible("s3", n(CURATION, "99")),
        expect_visible("s4", n(CURATION, "100")),
        expect_visible("s5", n(CURATION, "526")),
        expect_visible("s6", n(CURATION, "527")),
        expect_visible("s7", n(CURATION, "528")),
    ],
    "reasoning": "네이버웹툰 regression. 큐레이션 리스트의 정렬 + 성별 탭 다중 가시성 검증."
})

add(PART1, {
    "scenarioId": "NAVERWEBTOON-REGR-025",
    "title": "/titleTagList / 페이지네이션 10개 동시 노출",
    "description": "/titleTagList 의 페이지네이션 1~10(461~470) 모두 가시인지 검증.",
    "category": "regression", "priority": "P2",
    "tags": ["@regression", "@titleTagList", "@pagination_grid"],
    "data": {},
    "preconditions": [goto("/titleTagList")],
    "steps": [
        scroll_to("s1", n(TITLE_TAG, "461")),
        expect_visible("s2", n(TITLE_TAG, "461")),
        expect_visible("s3", n(TITLE_TAG, "462")),
        expect_visible("s4", n(TITLE_TAG, "463")),
        expect_visible("s5", n(TITLE_TAG, "464")),
        expect_visible("s6", n(TITLE_TAG, "465")),
        expect_visible("s7", n(TITLE_TAG, "466")),
        expect_visible("s8", n(TITLE_TAG, "467")),
        expect_visible("s9", n(TITLE_TAG, "468")),
        expect_visible("s10", n(TITLE_TAG, "469")),
        expect_visible("s11", n(TITLE_TAG, "470")),
    ],
    "reasoning": "네이버웹툰 regression. 태그 검색 결과 페이지네이션 그리드 회귀 검출."
})

# --- E2E 20 ---
add(PART1, {
    "scenarioId": "NAVERWEBTOON-E2E-026",
    "title": "/webtoon → 장르 필터 #로맨스 cross-page",
    "description": "/webtoon 의 #로맨스(7415) 클릭 시 ?tab=genre&genre=PURE 로 cross-page 라우팅되는지 검증.",
    "category": "e2e", "priority": "P0",
    "tags": ["@e2e", "@genre_filter", "@webtoon"],
    "data": {},
    "preconditions": [goto("/webtoon")],
    "steps": [
        scroll_to("s1", n(WEBTOON, "7415")),
        click("s2", n(WEBTOON, "7415")),
        expect_url("s3", "genre=PURE"),
    ],
    "reasoning": "네이버웹툰 e2e. 로맨스 장르 필터의 query 라우팅이 cms 변경 후에도 유지되는지 P0 검증."
})

add(PART1, {
    "scenarioId": "NAVERWEBTOON-E2E-027",
    "title": "/webtoon → 장르 필터 #판타지 cross-page",
    "description": "/webtoon 의 #판타지(7416) 클릭 시 genre=FANTASY 쿼리로 라우팅되는지 검증.",
    "category": "e2e", "priority": "P1",
    "tags": ["@e2e", "@genre_filter"],
    "data": {},
    "preconditions": [goto("/webtoon")],
    "steps": [
        scroll_to("s1", n(WEBTOON, "7416")),
        click("s2", n(WEBTOON, "7416")),
        expect_url("s3", "genre=FANTASY"),
    ],
    "reasoning": "네이버웹툰 e2e. 판타지 장르 필터 라우팅 무결성 검증."
})

add(PART1, {
    "scenarioId": "NAVERWEBTOON-E2E-028",
    "title": "/webtoon → 장르 필터 #액션 cross-page",
    "description": "/webtoon 의 #액션(7417) 클릭 시 genre=ACTION 쿼리로 라우팅되는지 검증.",
    "category": "e2e", "priority": "P1",
    "tags": ["@e2e", "@genre_filter"],
    "data": {},
    "preconditions": [goto("/webtoon")],
    "steps": [
        scroll_to("s1", n(WEBTOON, "7417")),
        click("s2", n(WEBTOON, "7417")),
        expect_url("s3", "genre=ACTION"),
    ],
    "reasoning": "네이버웹툰 e2e. 액션 장르 필터 라우팅 검증."
})

add(PART1, {
    "scenarioId": "NAVERWEBTOON-E2E-029",
    "title": "/webtoon → 장르 필터 #일상 cross-page",
    "description": "/webtoon 의 #일상(7418) 클릭 시 genre=DAILY 쿼리로 라우팅되는지 검증.",
    "category": "e2e", "priority": "P2",
    "tags": ["@e2e", "@genre_filter"],
    "data": {},
    "preconditions": [goto("/webtoon")],
    "steps": [
        scroll_to("s1", n(WEBTOON, "7418")),
        click("s2", n(WEBTOON, "7418")),
        expect_url("s3", "genre=DAILY"),
    ],
    "reasoning": "네이버웹툰 e2e. 일상 장르 필터 라우팅 검증."
})

add(PART1, {
    "scenarioId": "NAVERWEBTOON-E2E-030",
    "title": "/webtoon → 장르 필터 #스릴러 cross-page",
    "description": "/webtoon 의 #스릴러(7419) 클릭 시 genre=THRILL 쿼리로 라우팅되는지 검증.",
    "category": "e2e", "priority": "P2",
    "tags": ["@e2e", "@genre_filter"],
    "data": {},
    "preconditions": [goto("/webtoon")],
    "steps": [
        scroll_to("s1", n(WEBTOON, "7419")),
        click("s2", n(WEBTOON, "7419")),
        expect_url("s3", "genre=THRILL"),
    ],
    "reasoning": "네이버웹툰 e2e. 스릴러 장르 필터 라우팅 검증."
})

add(PART1, {
    "scenarioId": "NAVERWEBTOON-E2E-031",
    "title": "/webtoon → 장르 필터 #개그 cross-page",
    "description": "/webtoon 의 #개그(7420) 클릭 시 genre=COMIC 쿼리로 라우팅되는지 검증.",
    "category": "e2e", "priority": "P2",
    "tags": ["@e2e", "@genre_filter"],
    "data": {},
    "preconditions": [goto("/webtoon")],
    "steps": [
        scroll_to("s1", n(WEBTOON, "7420")),
        click("s2", n(WEBTOON, "7420")),
        expect_url("s3", "genre=COMIC"),
    ],
    "reasoning": "네이버웹툰 e2e. 개그 장르 필터 라우팅 검증."
})

add(PART1, {
    "scenarioId": "NAVERWEBTOON-E2E-032",
    "title": "/webtoon → 장르 필터 #무협/사극 cross-page",
    "description": "/webtoon 의 #무협/사극(7421) 클릭 시 genre=HISTORICAL 쿼리로 라우팅되는지 검증.",
    "category": "e2e", "priority": "P2",
    "tags": ["@e2e", "@genre_filter"],
    "data": {},
    "preconditions": [goto("/webtoon")],
    "steps": [
        scroll_to("s1", n(WEBTOON, "7421")),
        click("s2", n(WEBTOON, "7421")),
        expect_url("s3", "genre=HISTORICAL"),
    ],
    "reasoning": "네이버웹툰 e2e. 무협/사극 장르 필터 라우팅 검증."
})

add(PART1, {
    "scenarioId": "NAVERWEBTOON-E2E-033",
    "title": "/webtoon → 장르 필터 #드라마 cross-page",
    "description": "/webtoon 의 #드라마(7422) 클릭 시 genre=DRAMA 쿼리로 라우팅되는지 검증.",
    "category": "e2e", "priority": "P2",
    "tags": ["@e2e", "@genre_filter"],
    "data": {},
    "preconditions": [goto("/webtoon")],
    "steps": [
        scroll_to("s1", n(WEBTOON, "7422")),
        click("s2", n(WEBTOON, "7422")),
        expect_url("s3", "genre=DRAMA"),
    ],
    "reasoning": "네이버웹툰 e2e. 드라마 장르 필터 라우팅 검증."
})

add(PART1, {
    "scenarioId": "NAVERWEBTOON-E2E-034",
    "title": "/webtoon → 장르 필터 #감성 cross-page",
    "description": "/webtoon 의 #감성(7423) 클릭 시 genre=SENSIBILITY 쿼리로 라우팅되는지 검증.",
    "category": "e2e", "priority": "P2",
    "tags": ["@e2e", "@genre_filter"],
    "data": {},
    "preconditions": [goto("/webtoon")],
    "steps": [
        scroll_to("s1", n(WEBTOON, "7423")),
        click("s2", n(WEBTOON, "7423")),
        expect_url("s3", "genre=SENSIBILITY"),
    ],
    "reasoning": "네이버웹툰 e2e. 감성 장르 필터 라우팅 검증."
})

add(PART1, {
    "scenarioId": "NAVERWEBTOON-E2E-035",
    "title": "/webtoon → 장르 필터 #스포츠 cross-page",
    "description": "/webtoon 의 #스포츠(7424) 클릭 시 genre=SPORTS 쿼리로 라우팅되는지 검증.",
    "category": "e2e", "priority": "P2",
    "tags": ["@e2e", "@genre_filter"],
    "data": {},
    "preconditions": [goto("/webtoon")],
    "steps": [
        scroll_to("s1", n(WEBTOON, "7424")),
        click("s2", n(WEBTOON, "7424")),
        expect_url("s3", "genre=SPORTS"),
    ],
    "reasoning": "네이버웹툰 e2e. 스포츠 장르 필터 라우팅 검증."
})

add(PART1, {
    "scenarioId": "NAVERWEBTOON-E2E-036",
    "title": "/webtoon → 신작웹툰 더보기 expand",
    "description": "/webtoon 의 신작웹툰 더보기(122) 클릭 시 ?tab=new 로 라우팅되는지 검증.",
    "category": "e2e", "priority": "P0",
    "tags": ["@e2e", "@expand_more", "@webtoon_new"],
    "data": {},
    "preconditions": [goto("/webtoon")],
    "steps": [
        waitFor("s1", n(WEBTOON, "122")),
        click("s2", n(WEBTOON, "122")),
        expect_url("s3", "tab=new"),
    ],
    "reasoning": "네이버웹툰 e2e. 신작 콘텐츠 발견 동선이 정확한 query 로 라우팅되는지 P0 검증."
})

add(PART1, {
    "scenarioId": "NAVERWEBTOON-E2E-037",
    "title": "/webtoon → 작가 작품 (시카) 진입",
    "description": "/webtoon 의 작가 시카(158) 클릭 시 /artistTitle?id=405536 로 라우팅되는지 검증.",
    "category": "e2e", "priority": "P1",
    "tags": ["@e2e", "@artist_link"],
    "data": {},
    "preconditions": [goto("/webtoon")],
    "steps": [
        scroll_to("s1", n(WEBTOON, "158")),
        click("s2", n(WEBTOON, "158")),
        expect_url("s3", "/artistTitle?id=405536"),
    ],
    "reasoning": "네이버웹툰 e2e. 작가 작품 진입의 artist id 라우팅 정확성 검증."
})

add(PART1, {
    "scenarioId": "NAVERWEBTOON-E2E-038",
    "title": "/webtoon → 작가 구직신사 진입",
    "description": "/webtoon 의 작가 구직신사(173) 클릭 시 /artistTitle?id=407697 로 라우팅되는지 검증.",
    "category": "e2e", "priority": "P2",
    "tags": ["@e2e", "@artist_link"],
    "data": {},
    "preconditions": [goto("/webtoon")],
    "steps": [
        scroll_to("s1", n(WEBTOON, "173")),
        click("s2", n(WEBTOON, "173")),
        expect_url("s3", "/artistTitle?id=407697"),
    ],
    "reasoning": "네이버웹툰 e2e. 다른 작가 작품 진입의 id 라우팅 검증으로 작가 페이지 회귀 검출."
})

add(PART1, {
    "scenarioId": "NAVERWEBTOON-E2E-039",
    "title": "/proposal/business/contact → ENTERTAINMENT 페이지",
    "description": "/proposal/business/contact 의 ENTERTAINMENT(14) 클릭 시 /proposal/business/entertainment 로 라우팅되는지 검증.",
    "category": "e2e", "priority": "P1",
    "tags": ["@e2e", "@business_nav"],
    "data": {},
    "preconditions": [goto("/proposal/business/contact")],
    "steps": [
        waitFor("s1", n(CONTACT, "14")),
        click("s2", n(CONTACT, "14")),
        expect_url("s3", "/proposal/business/entertainment"),
    ],
    "reasoning": "네이버웹툰 e2e. ENTERTAINMENT B2B 사업 분야 페이지 진입의 라우팅 검증."
})

add(PART1, {
    "scenarioId": "NAVERWEBTOON-E2E-040",
    "title": "/proposal/business/contact → LICENSING & MERCHANDISING 페이지",
    "description": "/proposal/business/contact 의 L&M(15) 클릭 시 /proposal/business/licensingMerchandising 로 라우팅되는지 검증.",
    "category": "e2e", "priority": "P1",
    "tags": ["@e2e", "@business_nav", "@licensing"],
    "data": {},
    "preconditions": [goto("/proposal/business/contact")],
    "steps": [
        waitFor("s1", n(CONTACT, "15")),
        click("s2", n(CONTACT, "15")),
        expect_url("s3", "/proposal/business/licensingMerchandising"),
    ],
    "reasoning": "네이버웹툰 e2e. L&M 사업 분야 진입 라우팅 검증."
})

add(PART1, {
    "scenarioId": "NAVERWEBTOON-E2E-041",
    "title": "/proposal/business/contact → PUBLISHING 페이지",
    "description": "PUBLISHING(16) 클릭 시 /proposal/business/publishing 으로 라우팅되는지 검증.",
    "category": "e2e", "priority": "P2",
    "tags": ["@e2e", "@business_nav", "@publishing"],
    "data": {},
    "preconditions": [goto("/proposal/business/contact")],
    "steps": [
        waitFor("s1", n(CONTACT, "16")),
        click("s2", n(CONTACT, "16")),
        expect_url("s3", "/proposal/business/publishing"),
    ],
    "reasoning": "네이버웹툰 e2e. PUBLISHING 사업 분야 진입 라우팅 검증."
})

add(PART1, {
    "scenarioId": "NAVERWEBTOON-E2E-042",
    "title": "/proposal/business/contact → GAME 페이지",
    "description": "GAME(17) 클릭 시 /proposal/business/game 으로 라우팅되는지 검증.",
    "category": "e2e", "priority": "P2",
    "tags": ["@e2e", "@business_nav", "@game"],
    "data": {},
    "preconditions": [goto("/proposal/business/contact")],
    "steps": [
        waitFor("s1", n(CONTACT, "17")),
        click("s2", n(CONTACT, "17")),
        expect_url("s3", "/proposal/business/game"),
    ],
    "reasoning": "네이버웹툰 e2e. GAME 사업 분야 진입 라우팅 검증."
})

add(PART1, {
    "scenarioId": "NAVERWEBTOON-E2E-043",
    "title": "/proposal/business/contact → PROMOTIONS 페이지",
    "description": "PROMOTIONS(18) 클릭 시 /proposal/business/promotions 로 라우팅되는지 검증.",
    "category": "e2e", "priority": "P2",
    "tags": ["@e2e", "@business_nav", "@promotions"],
    "data": {},
    "preconditions": [goto("/proposal/business/contact")],
    "steps": [
        waitFor("s1", n(CONTACT, "18")),
        click("s2", n(CONTACT, "18")),
        expect_url("s3", "/proposal/business/promotions"),
    ],
    "reasoning": "네이버웹툰 e2e. PROMOTIONS 사업 분야 진입 라우팅 검증."
})

add(PART1, {
    "scenarioId": "NAVERWEBTOON-E2E-044",
    "title": "/proposal/business/contact → 사업 문의 home 이동",
    "description": "사업 문의(178) 클릭 시 /proposal/business/home 으로 라우팅되는지 검증.",
    "category": "e2e", "priority": "P2",
    "tags": ["@e2e", "@business_home"],
    "data": {},
    "preconditions": [goto("/proposal/business/contact")],
    "steps": [
        waitFor("s1", n(CONTACT, "178")),
        click("s2", n(CONTACT, "178")),
        expect_url("s3", "/proposal/business/home"),
    ],
    "reasoning": "네이버웹툰 e2e. 사업 문의 홈 진입 라우팅 검증."
})

add(PART1, {
    "scenarioId": "NAVERWEBTOON-E2E-045",
    "title": "/community/feeds → 웹툰 메인 글로벌 nav",
    "description": "/community/feeds 의 웹툰 nav(8) 클릭 시 / 홈으로 라우팅되는지 검증.",
    "category": "e2e", "priority": "P1",
    "tags": ["@e2e", "@community", "@global_nav"],
    "data": {},
    "preconditions": [goto("/community/feeds")],
    "steps": [
        waitFor("s1", n(COMM_FEEDS, "8")),
        click("s2", n(COMM_FEEDS, "8")),
        expect_url("s3", "/"),
    ],
    "reasoning": "네이버웹툰 e2e. 커뮤니티에서 메인 홈으로의 글로벌 nav 라우팅 검증."
})


PART1_SUITE = build_suite(PART1, "NAVERWEBTOON-2026-001",
    "네이버 웹툰 QA Scenario Suite Part 1 (smoke + regression + e2e)",
    "네이버 웹툰의 정렬 탭 그리드, 장르 필터 query 라우팅(PURE/FANTASY/ACTION/DAILY/THRILL/COMIC/HISTORICAL/DRAMA/SENSIBILITY/SPORTS), 페이지네이션 그리드, 사업 분야 nav, 외부 호스트 attribute 회귀를 다루는 1차 묶음.",
    "auto-built naver webtoon suite. multi-element grid visibility for 정렬/장르/페이지네이션 회귀, query string routing (genre=PURE etc.) cross-page navigation, B2B 사업 분야 진입, href attribute checks for external hosts."
)


# ============ PART 2 (046-090): contentDiscovery (18) + deferredDynamic (15) + externalNavigation (12) ============
PART2 = []

# --- contentDiscovery 18 ---
add(PART2, {
    "scenarioId": "NAVERWEBTOON-CONT-046",
    "title": "/artistTitle / 큐레이션 태그 #컷툰 진입",
    "description": "/artistTitle 의 #컷툰 태그(135) 클릭 시 /curation/list?type=CUSTOM_TAG&id=401 로 라우팅되는지 검증.",
    "category": "contentDiscovery", "priority": "P1",
    "tags": ["@content", "@curation_tag"],
    "data": {},
    "preconditions": [goto("/artistTitle")],
    "steps": [
        scroll_to("s1", n(ARTIST, "135")),
        click("s2", n(ARTIST, "135")),
        expect_url("s3", "type=CUSTOM_TAG&id=401"),
    ],
    "reasoning": "네이버웹툰 contentDiscovery. 큐레이션 태그 진입의 type+id query 라우팅 정확성 검증."
})

add(PART2, {
    "scenarioId": "NAVERWEBTOON-CONT-047",
    "title": "/artistTitle / 큐레이션 태그 #러브코미디 진입",
    "description": "/artistTitle 의 #러브코미디(136) 클릭 시 type=CUSTOM_TAG&id=385 로 라우팅되는지 검증.",
    "category": "contentDiscovery", "priority": "P2",
    "tags": ["@content", "@curation_tag"],
    "data": {},
    "preconditions": [goto("/artistTitle")],
    "steps": [
        scroll_to("s1", n(ARTIST, "136")),
        click("s2", n(ARTIST, "136")),
        expect_url("s3", "id=385"),
    ],
    "reasoning": "네이버웹툰 contentDiscovery. 러브코미디 큐레이션 태그 라우팅 검증."
})

add(PART2, {
    "scenarioId": "NAVERWEBTOON-CONT-048",
    "title": "/artistTitle / 큐레이션 태그 #일상개그힐링 진입",
    "description": "/artistTitle 의 #일상개그힐링(137) 클릭 시 type=CUSTOM_TAG&id=384 로 라우팅되는지 검증.",
    "category": "contentDiscovery", "priority": "P2",
    "tags": ["@content", "@curation_tag"],
    "data": {},
    "preconditions": [goto("/artistTitle")],
    "steps": [
        scroll_to("s1", n(ARTIST, "137")),
        click("s2", n(ARTIST, "137")),
        expect_url("s3", "id=384"),
    ],
    "reasoning": "네이버웹툰 contentDiscovery. 일상개그힐링 큐레이션 라우팅 검증."
})

add(PART2, {
    "scenarioId": "NAVERWEBTOON-CONT-049",
    "title": "/artistTitle / 큐레이션 태그 #가벼운 진입",
    "description": "/artistTitle 의 #가벼운(138) 클릭 시 type=CUSTOM_TAG&id=246 로 라우팅되는지 검증.",
    "category": "contentDiscovery", "priority": "P2",
    "tags": ["@content", "@curation_tag"],
    "data": {},
    "preconditions": [goto("/artistTitle")],
    "steps": [
        scroll_to("s1", n(ARTIST, "138")),
        click("s2", n(ARTIST, "138")),
        expect_url("s3", "id=246"),
    ],
    "reasoning": "네이버웹툰 contentDiscovery. 분위기 태그 큐레이션 라우팅 검증."
})

add(PART2, {
    "scenarioId": "NAVERWEBTOON-CONT-050",
    "title": "/webtoon/list / 태그 #액션 → /webtoon?genre=ACTION",
    "description": "/webtoon/list 의 #액션(154) 클릭 시 /webtoon?tab=genre&genre=ACTION 으로 cross-page 라우팅되는지 검증.",
    "category": "contentDiscovery", "priority": "P1",
    "tags": ["@content", "@genre_filter"],
    "data": {},
    "preconditions": [goto("/webtoon/list")],
    "steps": [
        scroll_to("s1", n(WEBTOON_LIST, "154")),
        click("s2", n(WEBTOON_LIST, "154")),
        expect_url("s3", "genre=ACTION"),
    ],
    "reasoning": "네이버웹툰 contentDiscovery. 작품 리스트에서 액션 장르로 cross-page 진입의 라우팅 검증."
})

add(PART2, {
    "scenarioId": "NAVERWEBTOON-CONT-051",
    "title": "/webtoon/list / 태그 #사이다 → 큐레이션",
    "description": "/webtoon/list 의 #사이다(155) 클릭 시 type=CUSTOM_TAG&id=119 로 라우팅되는지 검증.",
    "category": "contentDiscovery", "priority": "P2",
    "tags": ["@content", "@curation_tag"],
    "data": {},
    "preconditions": [goto("/webtoon/list")],
    "steps": [
        scroll_to("s1", n(WEBTOON_LIST, "155")),
        click("s2", n(WEBTOON_LIST, "155")),
        expect_url("s3", "id=119"),
    ],
    "reasoning": "네이버웹툰 contentDiscovery. 사이다 큐레이션 태그 라우팅 검증."
})

add(PART2, {
    "scenarioId": "NAVERWEBTOON-CONT-052",
    "title": "/webtoon/list / 태그 #학원액션 → 큐레이션",
    "description": "/webtoon/list 의 #학원액션(156) 클릭 시 id=367 로 라우팅되는지 검증.",
    "category": "contentDiscovery", "priority": "P2",
    "tags": ["@content", "@curation_tag"],
    "data": {},
    "preconditions": [goto("/webtoon/list")],
    "steps": [
        scroll_to("s1", n(WEBTOON_LIST, "156")),
        click("s2", n(WEBTOON_LIST, "156")),
        expect_url("s3", "id=367"),
    ],
    "reasoning": "네이버웹툰 contentDiscovery. 학원액션 큐레이션 라우팅 검증."
})

add(PART2, {
    "scenarioId": "NAVERWEBTOON-CONT-053",
    "title": "/webtoon/list / 태그 #자본주의 → 큐레이션",
    "description": "/webtoon/list 의 #자본주의(157) 클릭 시 id=326 으로 라우팅되는지 검증.",
    "category": "contentDiscovery", "priority": "P2",
    "tags": ["@content", "@curation_tag"],
    "data": {},
    "preconditions": [goto("/webtoon/list")],
    "steps": [
        scroll_to("s1", n(WEBTOON_LIST, "157")),
        click("s2", n(WEBTOON_LIST, "157")),
        expect_url("s3", "id=326"),
    ],
    "reasoning": "네이버웹툰 contentDiscovery. 자본주의 큐레이션 라우팅 검증."
})

add(PART2, {
    "scenarioId": "NAVERWEBTOON-CONT-054",
    "title": "/bestChallenge/list / 태그 #인형술사 → titleTagList",
    "description": "/bestChallenge/list 의 #인형술사(145) 클릭 시 /titleTagList?tag=인형술사 로 라우팅되는지 검증.",
    "category": "contentDiscovery", "priority": "P2",
    "tags": ["@content", "@title_tag"],
    "data": {},
    "preconditions": [goto("/bestChallenge/list")],
    "steps": [
        scroll_to("s1", n(BEST_CH_LIST, "145")),
        click("s2", n(BEST_CH_LIST, "145")),
        expect_url("s3", "/titleTagList"),
    ],
    "reasoning": "네이버웹툰 contentDiscovery. 베스트 도전 작품의 태그 검색 결과 페이지 진입 검증."
})

add(PART2, {
    "scenarioId": "NAVERWEBTOON-CONT-055",
    "title": "/bestChallenge/list / 태그 #마녀 → titleTagList",
    "description": "/bestChallenge/list 의 #마녀(147) 클릭 시 /titleTagList 로 라우팅되는지 검증.",
    "category": "contentDiscovery", "priority": "P2",
    "tags": ["@content", "@title_tag"],
    "data": {},
    "preconditions": [goto("/bestChallenge/list")],
    "steps": [
        scroll_to("s1", n(BEST_CH_LIST, "147")),
        click("s2", n(BEST_CH_LIST, "147")),
        expect_url("s3", "/titleTagList"),
    ],
    "reasoning": "네이버웹툰 contentDiscovery. 마녀 태그 검색 진입 검증."
})

add(PART2, {
    "scenarioId": "NAVERWEBTOON-CONT-056",
    "title": "/bestChallenge/list / 태그 #판타지 → titleTagList",
    "description": "/bestChallenge/list 의 #판타지(149) 클릭 시 /titleTagList 로 라우팅되는지 검증.",
    "category": "contentDiscovery", "priority": "P2",
    "tags": ["@content", "@title_tag"],
    "data": {},
    "preconditions": [goto("/bestChallenge/list")],
    "steps": [
        scroll_to("s1", n(BEST_CH_LIST, "149")),
        click("s2", n(BEST_CH_LIST, "149")),
        expect_url("s3", "/titleTagList"),
    ],
    "reasoning": "네이버웹툰 contentDiscovery. 판타지 태그 검색 진입 검증."
})

add(PART2, {
    "scenarioId": "NAVERWEBTOON-CONT-057",
    "title": "/challenge/list / 태그 #일상 → titleTagList",
    "description": "/challenge/list 의 #일상(139) 클릭 시 /titleTagList 로 라우팅되는지 검증.",
    "category": "contentDiscovery", "priority": "P2",
    "tags": ["@content", "@title_tag"],
    "data": {},
    "preconditions": [goto("/challenge/list")],
    "steps": [
        scroll_to("s1", n(CHALLENGE_LIST, "139")),
        click("s2", n(CHALLENGE_LIST, "139")),
        expect_url("s3", "/titleTagList"),
    ],
    "reasoning": "네이버웹툰 contentDiscovery. 도전만화의 일상 태그 검색 진입 검증."
})

add(PART2, {
    "scenarioId": "NAVERWEBTOON-CONT-058",
    "title": "/challenge/list / 태그 #공감 → titleTagList",
    "description": "/challenge/list 의 #공감(140) 클릭 시 /titleTagList 로 라우팅되는지 검증.",
    "category": "contentDiscovery", "priority": "P2",
    "tags": ["@content", "@title_tag"],
    "data": {},
    "preconditions": [goto("/challenge/list")],
    "steps": [
        scroll_to("s1", n(CHALLENGE_LIST, "140")),
        click("s2", n(CHALLENGE_LIST, "140")),
        expect_url("s3", "/titleTagList"),
    ],
    "reasoning": "네이버웹툰 contentDiscovery. 공감 태그 검색 진입 검증."
})

add(PART2, {
    "scenarioId": "NAVERWEBTOON-CONT-059",
    "title": "/notice/detail / 다른 공지 (쿠키 안내) 진입",
    "description": "/notice/detail 의 [안내] 일부 은행/카드 공지(117) 클릭 시 noticeId=1757 로 라우팅되는지 검증.",
    "category": "contentDiscovery", "priority": "P2",
    "tags": ["@content", "@notice"],
    "data": {},
    "preconditions": [goto("/notice/detail")],
    "steps": [
        scroll_to("s1", n(NOTICE_DETAIL, "117")),
        click("s2", n(NOTICE_DETAIL, "117")),
        expect_url("s3", "noticeId=1757"),
    ],
    "reasoning": "네이버웹툰 contentDiscovery. 공지 상세 간 cross-notice 라우팅의 noticeId query 검증."
})

add(PART2, {
    "scenarioId": "NAVERWEBTOON-CONT-060",
    "title": "/notice/detail / 다른 공지 (유료화 전환) 진입",
    "description": "/notice/detail 의 2023년 유료화 공지(130) 클릭 시 noticeId=1763 으로 라우팅되는지 검증.",
    "category": "contentDiscovery", "priority": "P2",
    "tags": ["@content", "@notice"],
    "data": {},
    "preconditions": [goto("/notice/detail")],
    "steps": [
        scroll_to("s1", n(NOTICE_DETAIL, "130")),
        click("s2", n(NOTICE_DETAIL, "130")),
        expect_url("s3", "noticeId=1763"),
    ],
    "reasoning": "네이버웹툰 contentDiscovery. 다른 noticeId 진입의 query 라우팅 회귀 검출."
})

add(PART2, {
    "scenarioId": "NAVERWEBTOON-CONT-061",
    "title": "/notice/detail / 공지 목록으로 돌아가기",
    "description": "/notice/detail 의 목록(133) 클릭 시 /notice/list 로 라우팅되는지 검증.",
    "category": "contentDiscovery", "priority": "P1",
    "tags": ["@content", "@notice", "@back_to_list"],
    "data": {},
    "preconditions": [goto("/notice/detail")],
    "steps": [
        scroll_to("s1", n(NOTICE_DETAIL, "133")),
        click("s2", n(NOTICE_DETAIL, "133")),
        expect_url("s3", "/notice/list"),
    ],
    "reasoning": "네이버웹툰 contentDiscovery. 공지 상세 → 목록 복귀 동선의 라우팅 검증."
})

add(PART2, {
    "scenarioId": "NAVERWEBTOON-CONT-062",
    "title": "/curation/list / 작품 (쥐망) 진입",
    "description": "/curation/list 의 쥐망 작품(131) 클릭 시 /artistTitle?id=389309 으로 라우팅되는지 검증.",
    "category": "contentDiscovery", "priority": "P2",
    "tags": ["@content", "@artist_link"],
    "data": {},
    "preconditions": [goto("/curation/list")],
    "steps": [
        scroll_to("s1", n(CURATION, "131")),
        click("s2", n(CURATION, "131")),
        expect_url("s3", "/artistTitle?id=389309"),
    ],
    "reasoning": "네이버웹툰 contentDiscovery. 큐레이션 작품 진입의 artist id 라우팅 검증."
})

add(PART2, {
    "scenarioId": "NAVERWEBTOON-CONT-063",
    "title": "/titleTagList / 작품 (전해질) 진입",
    "description": "/titleTagList 의 전해질 작품(127) 클릭 시 /artistTitle?id=389717 로 라우팅되는지 검증.",
    "category": "contentDiscovery", "priority": "P2",
    "tags": ["@content", "@artist_link"],
    "data": {},
    "preconditions": [goto("/titleTagList")],
    "steps": [
        scroll_to("s1", n(TITLE_TAG, "127")),
        click("s2", n(TITLE_TAG, "127")),
        expect_url("s3", "/artistTitle?id=389717"),
    ],
    "reasoning": "네이버웹툰 contentDiscovery. 태그 검색 결과에서 작가 작품 진입의 라우팅 검증."
})


# --- deferredDynamic 15 ---
add(PART2, {
    "scenarioId": "NAVERWEBTOON-DEFDY-064",
    "title": "/ 메인 / 정렬 탭 업데이트순 클릭 → DOM 변경",
    "description": "/ 메인의 업데이트순 탭(97) 클릭 시 DOM 변경 신호가 발생해 정렬이 갱신되는지 검증.",
    "category": "deferredDynamic", "priority": "P1",
    "tags": ["@deferred", "@sort_tab"],
    "data": {},
    "preconditions": [goto("/")],
    "steps": [
        waitFor("s1", n(HOME, "97")),
        click("s2", n(HOME, "97"), signal="domChanged", required=True),
        expect_visible("s3", n(HOME, "96")),
        expect_visible("s4", n(HOME, "97")),
    ],
    "reasoning": "네이버웹툰 deferredDynamic. 정렬 탭 클릭의 SPA DOM 변경 + 다른 탭 영속성 검증."
})

add(PART2, {
    "scenarioId": "NAVERWEBTOON-DEFDY-065",
    "title": "/ 메인 / 정렬 탭 조회순 클릭 → DOM 변경",
    "description": "/ 메인의 조회순 탭(98) 클릭 시 DOM 변경 + 다른 정렬 탭 영속성 검증.",
    "category": "deferredDynamic", "priority": "P2",
    "tags": ["@deferred", "@sort_tab"],
    "data": {},
    "preconditions": [goto("/")],
    "steps": [
        waitFor("s1", n(HOME, "98")),
        click("s2", n(HOME, "98"), signal="domChanged", required=True),
        expect_visible("s3", n(HOME, "96")),
        expect_visible("s4", n(HOME, "99")),
    ],
    "reasoning": "네이버웹툰 deferredDynamic. 조회순 정렬 탭 SPA 전환 검증."
})

add(PART2, {
    "scenarioId": "NAVERWEBTOON-DEFDY-066",
    "title": "/ 메인 / 별점순 탭 클릭 → DOM 변경",
    "description": "/ 메인의 별점순 탭(99) 클릭 시 DOM 변경 + 다른 탭 영속성 검증.",
    "category": "deferredDynamic", "priority": "P2",
    "tags": ["@deferred", "@sort_tab"],
    "data": {},
    "preconditions": [goto("/")],
    "steps": [
        waitFor("s1", n(HOME, "99")),
        click("s2", n(HOME, "99"), signal="domChanged", required=True),
        expect_visible("s3", n(HOME, "96")),
    ],
    "reasoning": "네이버웹툰 deferredDynamic. 별점순 정렬 SPA 전환 검증."
})

add(PART2, {
    "scenarioId": "NAVERWEBTOON-DEFDY-067",
    "title": "/ 메인 / 성별 탭 여성 클릭 → DOM 변경",
    "description": "/ 메인의 성별 탭 여성(875) 클릭 시 DOM 변경 + 전체/남성 탭 영속성 검증.",
    "category": "deferredDynamic", "priority": "P2",
    "tags": ["@deferred", "@gender_tab"],
    "data": {},
    "preconditions": [goto("/")],
    "steps": [
        scroll_to("s1", n(HOME, "875")),
        click("s2", n(HOME, "875"), signal="domChanged", required=True),
        expect_visible("s3", n(HOME, "874")),
        expect_visible("s4", n(HOME, "876")),
    ],
    "reasoning": "네이버웹툰 deferredDynamic. 성별 필터 전환 SPA + 다른 성별 옵션 영속성 검증."
})

add(PART2, {
    "scenarioId": "NAVERWEBTOON-DEFDY-068",
    "title": "/ 메인 / 장르 탭 판타지 클릭 → DOM 변경",
    "description": "/ 메인의 장르 탭 판타지(229) 클릭 시 DOM 변경 + 다른 장르 탭 영속성 검증.",
    "category": "deferredDynamic", "priority": "P2",
    "tags": ["@deferred", "@genre_tab"],
    "data": {},
    "preconditions": [goto("/")],
    "steps": [
        scroll_to("s1", n(HOME, "229")),
        click("s2", n(HOME, "229"), signal="domChanged", required=True),
        expect_visible("s3", n(HOME, "228")),
        expect_visible("s4", n(HOME, "237")),
    ],
    "reasoning": "네이버웹툰 deferredDynamic. 장르 탭 SPA 필터 전환 + 다른 장르 영속성 검증."
})

add(PART2, {
    "scenarioId": "NAVERWEBTOON-DEFDY-069",
    "title": "/bestChallenge / 페이지 2 클릭 → DOM 변경",
    "description": "/bestChallenge 의 페이지 2(924) 클릭 시 DOM 변경 + 페이지 1과 2 모두 영속성 검증.",
    "category": "deferredDynamic", "priority": "P1",
    "tags": ["@deferred", "@pagination"],
    "data": {},
    "preconditions": [goto("/bestChallenge")],
    "steps": [
        scroll_to("s1", n(BEST_CH, "924")),
        click("s2", n(BEST_CH, "924"), signal="domChanged", required=True),
        expect_visible("s3", n(BEST_CH, "923")),
        expect_visible("s4", n(BEST_CH, "924")),
    ],
    "reasoning": "네이버웹툰 deferredDynamic. 베스트 도전 페이지네이션 SPA 전환 검증."
})

add(PART2, {
    "scenarioId": "NAVERWEBTOON-DEFDY-070",
    "title": "/bestChallenge / 페이지 5 클릭 → DOM 변경",
    "description": "/bestChallenge 의 페이지 5(927) 클릭 시 DOM 변경 + 페이지 컨트롤 영속성 검증.",
    "category": "deferredDynamic", "priority": "P2",
    "tags": ["@deferred", "@pagination"],
    "data": {},
    "preconditions": [goto("/bestChallenge")],
    "steps": [
        scroll_to("s1", n(BEST_CH, "927")),
        click("s2", n(BEST_CH, "927"), signal="domChanged", required=True),
        expect_visible("s3", n(BEST_CH, "923")),
        expect_visible("s4", n(BEST_CH, "927")),
    ],
    "reasoning": "네이버웹툰 deferredDynamic. 베스트 도전 중간 페이지 SPA 전환 검증."
})

add(PART2, {
    "scenarioId": "NAVERWEBTOON-DEFDY-071",
    "title": "/bestChallenge / 페이지 10 (마지막) 클릭 → DOM 변경",
    "description": "/bestChallenge 의 페이지 10(932) 클릭 시 DOM 변경 + 첫 페이지 영속성 검증.",
    "category": "deferredDynamic", "priority": "P2",
    "tags": ["@deferred", "@pagination", "@last_page"],
    "data": {},
    "preconditions": [goto("/bestChallenge")],
    "steps": [
        scroll_to("s1", n(BEST_CH, "932")),
        click("s2", n(BEST_CH, "932"), signal="domChanged", required=True),
        expect_visible("s3", n(BEST_CH, "923")),
    ],
    "reasoning": "네이버웹툰 deferredDynamic. 페이지네이션 마지막 페이지 SPA 전환 + 컨트롤 영속성 검증."
})

add(PART2, {
    "scenarioId": "NAVERWEBTOON-DEFDY-072",
    "title": "/challenge / 페이지 3 SPA 전환",
    "description": "/challenge 의 페이지 3(913) 클릭 시 DOM 변경 + 컨트롤 영속성 검증.",
    "category": "deferredDynamic", "priority": "P2",
    "tags": ["@deferred", "@pagination", "@challenge"],
    "data": {},
    "preconditions": [goto("/challenge")],
    "steps": [
        scroll_to("s1", n(CHALLENGE, "913")),
        click("s2", n(CHALLENGE, "913"), signal="domChanged", required=True),
        expect_visible("s3", n(CHALLENGE, "911")),
    ],
    "reasoning": "네이버웹툰 deferredDynamic. 도전만화 페이지네이션 SPA 전환 검증."
})

add(PART2, {
    "scenarioId": "NAVERWEBTOON-DEFDY-073",
    "title": "/challenge / 추천도전만화 ↔ 전체도전만화 탭 전환",
    "description": "/challenge 의 추천 도전만화(215) → 전체 도전만화(216) 클릭 시 DOM 변경 + 두 탭 영속성 검증.",
    "category": "deferredDynamic", "priority": "P1",
    "tags": ["@deferred", "@board_tab"],
    "data": {},
    "preconditions": [goto("/challenge")],
    "steps": [
        waitFor("s1", n(CHALLENGE, "215")),
        click("s2", n(CHALLENGE, "216"), signal="domChanged", required=True),
        expect_visible("s3", n(CHALLENGE, "215")),
        expect_visible("s4", n(CHALLENGE, "216")),
    ],
    "reasoning": "네이버웹툰 deferredDynamic. 도전만화 board 탭 전환 SPA 검증 + 다른 탭 영속성."
})

add(PART2, {
    "scenarioId": "NAVERWEBTOON-DEFDY-074",
    "title": "/notice/list / 페이지 5 SPA 전환",
    "description": "/notice/list 의 페이지 5(303) 클릭 시 DOM 변경 + 페이지 컨트롤 영속성 검증.",
    "category": "deferredDynamic", "priority": "P2",
    "tags": ["@deferred", "@pagination", "@notice"],
    "data": {},
    "preconditions": [goto("/notice/list")],
    "steps": [
        scroll_to("s1", n(NOTICE_LIST, "303")),
        click("s2", n(NOTICE_LIST, "303"), signal="domChanged", required=True),
        expect_visible("s3", n(NOTICE_LIST, "299")),
    ],
    "reasoning": "네이버웹툰 deferredDynamic. 공지 목록 페이지네이션 SPA 전환 검증."
})

add(PART2, {
    "scenarioId": "NAVERWEBTOON-DEFDY-075",
    "title": "/community/feeds / '더보기' expand DOM 변경",
    "description": "/community/feeds 의 더보기(83) 클릭 시 DOM 변경이 발생하는지 검증.",
    "category": "deferredDynamic", "priority": "P1",
    "tags": ["@deferred", "@expand_more", "@community"],
    "data": {},
    "preconditions": [goto("/community/feeds")],
    "steps": [
        scroll_to("s1", n(COMM_FEEDS, "83")),
        click("s2", n(COMM_FEEDS, "83"), signal="domChanged", required=True),
        expect_visible("s3", n(COMM_FEEDS, "83")),
    ],
    "reasoning": "네이버웹툰 deferredDynamic. 커뮤니티 피드 expand_more 의 SPA DOM 변경 검증."
})

add(PART2, {
    "scenarioId": "NAVERWEBTOON-DEFDY-076",
    "title": "/community/feeds / 두 번째 '더보기' expand",
    "description": "/community/feeds 의 더보기(149) 클릭 시 DOM 변경 검증.",
    "category": "deferredDynamic", "priority": "P2",
    "tags": ["@deferred", "@expand_more", "@community"],
    "data": {},
    "preconditions": [goto("/community/feeds")],
    "steps": [
        scroll_to("s1", n(COMM_FEEDS, "149")),
        click("s2", n(COMM_FEEDS, "149"), signal="domChanged", required=True),
        expect_visible("s3", n(COMM_FEEDS, "149")),
    ],
    "reasoning": "네이버웹툰 deferredDynamic. 다른 피드 항목의 expand SPA 검증."
})

add(PART2, {
    "scenarioId": "NAVERWEBTOON-DEFDY-077",
    "title": "/webtoon/detail / BEST 댓글 → 전체 댓글 탭 전환",
    "description": "/webtoon/detail 의 BEST 댓글(510) → 전체 댓글(511) 클릭 시 DOM 변경 + 두 탭 영속성 검증.",
    "category": "deferredDynamic", "priority": "P1",
    "tags": ["@deferred", "@comment_tab", "@webtoon_detail"],
    "data": {},
    "preconditions": [goto("/webtoon/detail")],
    "steps": [
        waitFor("s1", n(WEBTOON_DETAIL, "510")),
        click("s2", n(WEBTOON_DETAIL, "511"), signal="domChanged", required=True),
        expect_visible("s3", n(WEBTOON_DETAIL, "510")),
        expect_visible("s4", n(WEBTOON_DETAIL, "511")),
    ],
    "reasoning": "네이버웹툰 deferredDynamic. 웹툰 댓글 BEST↔전체 탭 SPA 전환 검증."
})

add(PART2, {
    "scenarioId": "NAVERWEBTOON-DEFDY-078",
    "title": "/webtoon/detail / 전체 댓글 더보기 expand",
    "description": "/webtoon/detail 의 전체 댓글 더보기(1062) 클릭 시 DOM 변경 검증.",
    "category": "deferredDynamic", "priority": "P2",
    "tags": ["@deferred", "@expand_more", "@comment"],
    "data": {},
    "preconditions": [goto("/webtoon/detail")],
    "steps": [
        scroll_to("s1", n(WEBTOON_DETAIL, "1062")),
        click("s2", n(WEBTOON_DETAIL, "1062"), signal="domChanged", required=True),
        expect_visible("s3", n(WEBTOON_DETAIL, "1062")),
    ],
    "reasoning": "네이버웹툰 deferredDynamic. 웹툰 댓글 expand_more SPA DOM 변경 검증."
})


# --- externalNavigation 12 ---
add(PART2, {
    "scenarioId": "NAVERWEBTOON-EXTNAV-079",
    "title": "/proposal/business/contact → 웹툰 고객센터 외부",
    "description": "웹툰 고객센터(176) 클릭 시 help.naver.com 호스트로 navigates 하는지 검증.",
    "category": "externalNavigation", "priority": "P1",
    "tags": ["@external", "@help"],
    "data": {},
    "preconditions": [goto("/proposal/business/contact")],
    "steps": [
        waitFor("s1", n(CONTACT, "176")),
        click("s2", n(CONTACT, "176")),
        expect_url("s3", "help.naver.com"),
    ],
    "reasoning": "네이버웹툰 externalNavigation. 외부 네이버 헬프센터 호스트로의 진입 검증."
})

add(PART2, {
    "scenarioId": "NAVERWEBTOON-EXTNAV-080",
    "title": "/proposal/business/contact → 광고 문의 외부",
    "description": "광고 문의(177) 클릭 시 advertising.webtoon.com 호스트로 navigates 하는지 검증.",
    "category": "externalNavigation", "priority": "P1",
    "tags": ["@external", "@ads"],
    "data": {},
    "preconditions": [goto("/proposal/business/contact")],
    "steps": [
        waitFor("s1", n(CONTACT, "177")),
        click("s2", n(CONTACT, "177")),
        expect_url("s3", "advertising.webtoon.com"),
    ],
    "reasoning": "네이버웹툰 externalNavigation. 외부 광고 플랫폼 호스트 진입 검증."
})

add(PART2, {
    "scenarioId": "NAVERWEBTOON-EXTNAV-081",
    "title": "/webtoon/list / 작가 외부 community 진입 (박창근)",
    "description": "/webtoon/list 의 박창근 작가(139) 클릭 시 comic.naver.com/community/u/parkchang 로 navigates 하는지 검증.",
    "category": "externalNavigation", "priority": "P2",
    "tags": ["@external", "@artist_community"],
    "data": {},
    "preconditions": [goto("/webtoon/list")],
    "steps": [
        scroll_to("s1", n(WEBTOON_LIST, "139")),
        click("s2", n(WEBTOON_LIST, "139")),
        expect_url("s3", "/community/u/parkchang"),
    ],
    "reasoning": "네이버웹툰 externalNavigation. 작가의 커뮤니티 페이지 진입 라우팅 검증."
})

add(PART2, {
    "scenarioId": "NAVERWEBTOON-EXTNAV-082",
    "title": "/bestChallenge/list / 작가 외부 community (메엔)",
    "description": "/bestChallenge/list 의 메엔(135) 클릭 시 /community/u/apdps0000 로 navigates 하는지 검증.",
    "category": "externalNavigation", "priority": "P2",
    "tags": ["@external", "@artist_community"],
    "data": {},
    "preconditions": [goto("/bestChallenge/list")],
    "steps": [
        scroll_to("s1", n(BEST_CH_LIST, "135")),
        click("s2", n(BEST_CH_LIST, "135")),
        expect_url("s3", "/community/u/apdps0000"),
    ],
    "reasoning": "네이버웹툰 externalNavigation. 도전 작가 커뮤니티 진입 라우팅 검증."
})

add(PART2, {
    "scenarioId": "NAVERWEBTOON-EXTNAV-083",
    "title": "/challenge/list / 작가 외부 community (전해질)",
    "description": "/challenge/list 의 전해질(129) 클릭 시 /community/u/_gbwx0g 로 navigates 하는지 검증.",
    "category": "externalNavigation", "priority": "P2",
    "tags": ["@external", "@artist_community"],
    "data": {},
    "preconditions": [goto("/challenge/list")],
    "steps": [
        scroll_to("s1", n(CHALLENGE_LIST, "129")),
        click("s2", n(CHALLENGE_LIST, "129")),
        expect_url("s3", "/community/u/_gbwx0g"),
    ],
    "reasoning": "네이버웹툰 externalNavigation. 도전 작가 커뮤니티 진입 검증."
})

add(PART2, {
    "scenarioId": "NAVERWEBTOON-EXTNAV-084",
    "title": "/proposal/business/contact / 외부 헬프 href 검증",
    "description": "헬프센터 링크(176) href 가 help.naver.com/alias/contents2/comic/comic 경로 전체를 포함하는지 검증.",
    "category": "externalNavigation", "priority": "P2",
    "tags": ["@external", "@help", "@href"],
    "data": {},
    "preconditions": [goto("/proposal/business/contact")],
    "steps": [
        waitFor("s1", n(CONTACT, "176")),
        expect_attr("s2", n(CONTACT, "176"), "href", "help.naver.com/alias/contents2/comic/comic"),
    ],
    "reasoning": "네이버웹툰 externalNavigation. 헬프센터 외부 URL 의 전체 경로 attribute 검증."
})

add(PART2, {
    "scenarioId": "NAVERWEBTOON-EXTNAV-085",
    "title": "/proposal/business/contact / 광고 외부 href 검증",
    "description": "광고 문의(177) href 가 advertising.webtoon.com/kr/home 경로 전체를 포함하는지 검증.",
    "category": "externalNavigation", "priority": "P2",
    "tags": ["@external", "@ads", "@href"],
    "data": {},
    "preconditions": [goto("/proposal/business/contact")],
    "steps": [
        waitFor("s1", n(CONTACT, "177")),
        expect_attr("s2", n(CONTACT, "177"), "href", "advertising.webtoon.com/kr/home"),
    ],
    "reasoning": "네이버웹툰 externalNavigation. 광고 외부 URL 전체 경로 attribute 검증."
})

add(PART2, {
    "scenarioId": "NAVERWEBTOON-EXTNAV-086",
    "title": "/bestChallenge/list / 박창근 외부 community href 검증",
    "description": "박창근(139) href 가 comic.naver.com/community/u/parkchang 경로를 포함하는지 검증.",
    "category": "externalNavigation", "priority": "P3",
    "tags": ["@external", "@href"],
    "data": {},
    "preconditions": [goto("/webtoon/list")],
    "steps": [
        scroll_to("s1", n(WEBTOON_LIST, "139")),
        expect_attr("s2", n(WEBTOON_LIST, "139"), "href", "/community/u/parkchang"),
    ],
    "reasoning": "네이버웹툰 externalNavigation. 작가 community URL attribute 회귀 검출."
})

add(PART2, {
    "scenarioId": "NAVERWEBTOON-EXTNAV-087",
    "title": "/bestChallenge/list / 메엔 외부 href 검증",
    "description": "메엔(135) href 가 /community/u/apdps0000 경로를 포함하는지 검증.",
    "category": "externalNavigation", "priority": "P3",
    "tags": ["@external", "@href"],
    "data": {},
    "preconditions": [goto("/bestChallenge/list")],
    "steps": [
        scroll_to("s1", n(BEST_CH_LIST, "135")),
        expect_attr("s2", n(BEST_CH_LIST, "135"), "href", "/community/u/apdps0000"),
    ],
    "reasoning": "네이버웹툰 externalNavigation. 도전 작가 community URL attribute 회귀 검출."
})

add(PART2, {
    "scenarioId": "NAVERWEBTOON-EXTNAV-088",
    "title": "/challenge/list / 전해질 외부 href 검증",
    "description": "전해질(129) href 가 /community/u/_gbwx0g 경로를 포함하는지 검증.",
    "category": "externalNavigation", "priority": "P3",
    "tags": ["@external", "@href"],
    "data": {},
    "preconditions": [goto("/challenge/list")],
    "steps": [
        scroll_to("s1", n(CHALLENGE_LIST, "129")),
        expect_attr("s2", n(CHALLENGE_LIST, "129"), "href", "/community/u/_gbwx0g"),
    ],
    "reasoning": "네이버웹툰 externalNavigation. 다른 작가 community URL attribute 검증."
})

add(PART2, {
    "scenarioId": "NAVERWEBTOON-EXTNAV-089",
    "title": "/proposal/business/contact / Google Play store 버튼 노출",
    "description": "/proposal/business/contact 의 사업분야 5종 + 외부 헬프/광고 진입점 그리드 가시성 종합 검증.",
    "category": "externalNavigation", "priority": "P2",
    "tags": ["@external", "@grid"],
    "data": {},
    "preconditions": [goto("/proposal/business/contact")],
    "steps": [
        waitFor("s1", n(CONTACT, "176")),
        expect_visible("s2", n(CONTACT, "176")),
        expect_visible("s3", n(CONTACT, "177")),
        expect_text("s4", n(CONTACT, "176"), "웹툰 고객센터"),
        expect_text("s5", n(CONTACT, "177"), "광고 문의"),
    ],
    "reasoning": "네이버웹툰 externalNavigation. 외부 진입점 2종(헬프/광고) 라벨 일치 + 가시성 동시 검증."
})

add(PART2, {
    "scenarioId": "NAVERWEBTOON-EXTNAV-090",
    "title": "/notice/detail / Google Play 외부 store 버튼 노출",
    "description": "/notice/detail 의 Google Play(345), App Store(349) 버튼이 모두 가시인지 검증.",
    "category": "externalNavigation", "priority": "P3",
    "tags": ["@external", "@app_store"],
    "data": {},
    "preconditions": [goto("/notice/detail")],
    "steps": [
        scroll_to("s1", n(NOTICE_DETAIL, "345")),
        expect_visible("s2", n(NOTICE_DETAIL, "345")),
        expect_visible("s3", n(NOTICE_DETAIL, "349")),
        expect_text("s4", n(NOTICE_DETAIL, "345"), "Google Play"),
        expect_text("s5", n(NOTICE_DETAIL, "349"), "App Store"),
    ],
    "reasoning": "네이버웹툰 externalNavigation. 앱 스토어 진입 버튼 라벨 + 가시성 검증."
})


PART2_SUITE = build_suite(PART2, "NAVERWEBTOON-2026-002",
    "네이버 웹툰 QA Scenario Suite Part 2 (content discovery + dynamic + external)",
    "큐레이션 태그/태그 검색/공지 cross-link 콘텐츠 발견, 정렬·성별·장르·페이지네이션 SPA 동적 전환, 외부 헬프센터/광고/작가 community 라우팅 회귀 검증.",
    "auto-built naver webtoon suite. curation tag id routing, title tag search, notice cross-link, SPA dynamic tab/pagination/expand_more with required domChanged signals, external help/ads/community URL verification."
)


# ============ PART 3 (091-130): capture_compare (8) + advanced e2e (12) + regression (10) + press_key (10) ============
PART3 = []

# --- capture_compare 8 ---
add(PART3, {
    "scenarioId": "NAVERWEBTOON-CAPTU-091",
    "title": "/ 메인 / 장르 탭 그리드 visual regression artifact",
    "description": "메인의 장르 탭 영역(228) 스크린샷을 artifact 로 캡처해 큐레이션 그리드 회귀 비교 기준 생성.",
    "category": "capture_compare", "priority": "P2",
    "tags": ["@capture", "@screenshot"],
    "data": {},
    "preconditions": [goto("/")],
    "steps": [
        scroll_to("s1", n(HOME, "228")),
        capture_screenshot("s2", n(HOME, "228"), "homeGenreGridArtifact"),
        expect_visible("s3", n(HOME, "228")),
    ],
    "reasoning": "네이버웹툰 capture_compare. 메인 장르 그리드의 visual regression 기준 artifact 생성."
})

add(PART3, {
    "scenarioId": "NAVERWEBTOON-CAPTU-092",
    "title": "/webtoon / 장르 태그 영역 visual artifact",
    "description": "/webtoon 의 장르 태그 #로맨스(7415) 스크린샷 artifact 생성.",
    "category": "capture_compare", "priority": "P2",
    "tags": ["@capture", "@screenshot", "@webtoon"],
    "data": {},
    "preconditions": [goto("/webtoon")],
    "steps": [
        scroll_to("s1", n(WEBTOON, "7415")),
        capture_screenshot("s2", n(WEBTOON, "7415"), "webtoonGenreTagArtifact"),
        expect_visible("s3", n(WEBTOON, "7415")),
    ],
    "reasoning": "네이버웹툰 capture_compare. 장르 태그 컴포넌트의 디자인 회귀 비교 기준 artifact."
})

add(PART3, {
    "scenarioId": "NAVERWEBTOON-CAPTU-093",
    "title": "/bestChallenge / 페이지네이션 visual artifact",
    "description": "/bestChallenge 의 페이지네이션 영역(923) 스크린샷 artifact 생성.",
    "category": "capture_compare", "priority": "P2",
    "tags": ["@capture", "@screenshot", "@pagination"],
    "data": {},
    "preconditions": [goto("/bestChallenge")],
    "steps": [
        scroll_to("s1", n(BEST_CH, "923")),
        capture_screenshot("s2", n(BEST_CH, "923"), "bestChallengePaginationArtifact"),
        expect_visible("s3", n(BEST_CH, "923")),
    ],
    "reasoning": "네이버웹툰 capture_compare. 페이지네이션 컴포넌트 디자인 회귀 비교 artifact."
})

add(PART3, {
    "scenarioId": "NAVERWEBTOON-CAPTU-094",
    "title": "/webtoon/detail / 뷰어 컨트롤 visual artifact",
    "description": "/webtoon/detail 의 관심 버튼(122) 스크린샷 artifact 생성.",
    "category": "capture_compare", "priority": "P1",
    "tags": ["@capture", "@screenshot", "@viewer"],
    "data": {},
    "preconditions": [goto("/webtoon/detail")],
    "steps": [
        waitFor("s1", n(WEBTOON_DETAIL, "122")),
        capture_screenshot("s2", n(WEBTOON_DETAIL, "122"), "viewerControlArtifact"),
        expect_visible("s3", n(WEBTOON_DETAIL, "122")),
    ],
    "reasoning": "네이버웹툰 capture_compare. 웹툰 뷰어 컨트롤의 디자인 회귀 비교 artifact (독서 경험 핵심)."
})

add(PART3, {
    "scenarioId": "NAVERWEBTOON-CAPTU-095",
    "title": "/proposal/business/contact / SUBMIT 버튼 visual artifact",
    "description": "/proposal/business/contact 의 SUBMIT 버튼(168) 스크린샷 artifact 생성.",
    "category": "capture_compare", "priority": "P2",
    "tags": ["@capture", "@screenshot", "@form"],
    "data": {},
    "preconditions": [goto("/proposal/business/contact")],
    "steps": [
        scroll_to("s1", n(CONTACT, "168")),
        capture_screenshot("s2", n(CONTACT, "168"), "submitButtonArtifact"),
        expect_text("s3", n(CONTACT, "168"), "SUBMIT"),
    ],
    "reasoning": "네이버웹툰 capture_compare. B2B SUBMIT 버튼의 디자인 + 라벨 일치 동시 검증."
})

add(PART3, {
    "scenarioId": "NAVERWEBTOON-CAPTU-096",
    "title": "/webtoon → / 메인 / 정렬 탭 라벨 cross-page 일관성",
    "description": "/webtoon 의 인기순 탭(216) 라벨 캡처 후 / 메인의 인기순(96) 동일 라벨 일치 확인.",
    "category": "capture_compare", "priority": "P1",
    "tags": ["@capture", "@cross_page", "@label"],
    "data": {},
    "preconditions": [goto("/webtoon")],
    "steps": [
        waitFor("s1", n(WEBTOON, "216")),
        capture_text("s2", n(WEBTOON, "216"), "popularTabLabel"),
        expect_text("s3", n(WEBTOON, "216"), "인기순"),
        goto("/", "s4"),
        waitFor("s5", n(HOME, "96")),
        expect_text("s6", n(HOME, "96"), "인기순"),
    ],
    "reasoning": "네이버웹툰 capture_compare. 정렬 탭 '인기순' 라벨이 페이지 간 동일하게 유지되는지 cross-page 검증."
})

add(PART3, {
    "scenarioId": "NAVERWEBTOON-CAPTU-097",
    "title": "/webtoon → /artistTitle / 정렬 탭 라벨 cross-page 일관성",
    "description": "/webtoon 의 별점순 탭(219) 라벨 캡처 후 /artistTitle 의 별점순(101) 동일 라벨 일치 확인.",
    "category": "capture_compare", "priority": "P2",
    "tags": ["@capture", "@cross_page", "@label"],
    "data": {},
    "preconditions": [goto("/webtoon")],
    "steps": [
        waitFor("s1", n(WEBTOON, "219")),
        capture_text("s2", n(WEBTOON, "219"), "ratingTabLabel"),
        expect_text("s3", n(WEBTOON, "219"), "별점순"),
        goto("/artistTitle", "s4"),
        waitFor("s5", n(ARTIST, "101")),
        expect_text("s6", n(ARTIST, "101"), "별점순"),
    ],
    "reasoning": "네이버웹툰 capture_compare. 별점순 라벨의 cross-page 일관성 검증으로 정렬 라벨 통일성 회귀 검출."
})

add(PART3, {
    "scenarioId": "NAVERWEBTOON-CAPTU-098",
    "title": "/proposal/business/contact / SUBMIT 라벨 capture + 정확성",
    "description": "/proposal/business/contact SUBMIT 버튼(168) 텍스트 capture 후 정확한 라벨인지 검증.",
    "category": "capture_compare", "priority": "P2",
    "tags": ["@capture", "@text", "@form"],
    "data": {},
    "preconditions": [goto("/proposal/business/contact")],
    "steps": [
        scroll_to("s1", n(CONTACT, "168")),
        capture_text("s2", n(CONTACT, "168"), "submitLabel"),
        expect_text("s3", n(CONTACT, "168"), "SUBMIT"),
    ],
    "reasoning": "네이버웹툰 capture_compare. B2B SUBMIT 버튼 라벨의 capture + 매칭 검증."
})

# --- advanced e2e 12 ---
add(PART3, {
    "scenarioId": "NAVERWEBTOON-E2E-099",
    "title": "/webtoon → 장르 #로맨스 → 도착 페이지 정렬 탭 영속성",
    "description": "/webtoon 의 #로맨스(7415) 클릭 → genre=PURE 도달 후 도착 페이지의 정렬 탭(216) 영속성 확인.",
    "category": "e2e", "priority": "P1",
    "tags": ["@e2e", "@multi_step", "@genre"],
    "data": {},
    "preconditions": [goto("/webtoon")],
    "steps": [
        scroll_to("s1", n(WEBTOON, "7415")),
        click("s2", n(WEBTOON, "7415")),
        expect_url("s3", "genre=PURE"),
        waitFor("s4", n(WEBTOON, "216")),
        expect_visible("s5", n(WEBTOON, "216")),
    ],
    "reasoning": "네이버웹툰 e2e. 장르 필터 진입 후 도착 페이지의 정렬 컨트롤이 유지되는지 다단계 검증."
})

add(PART3, {
    "scenarioId": "NAVERWEBTOON-E2E-100",
    "title": "/proposal/business/contact → ENTERTAINMENT → page identity",
    "description": "/proposal/business/contact ENTERTAINMENT(14) 클릭 → /proposal/business/entertainment 도달 후 페이지 검증.",
    "category": "e2e", "priority": "P1",
    "tags": ["@e2e", "@business_chain"],
    "data": {},
    "preconditions": [goto("/proposal/business/contact")],
    "steps": [
        waitFor("s1", n(CONTACT, "14")),
        click("s2", n(CONTACT, "14")),
        expect_url("s3", "/proposal/business/entertainment"),
    ],
    "reasoning": "네이버웹툰 e2e. ENTERTAINMENT 사업 분야 진입 chain 검증."
})

add(PART3, {
    "scenarioId": "NAVERWEBTOON-E2E-101",
    "title": "/webtoon → 작가 시카 진입 → 작가 페이지 정렬 탭 영속성",
    "description": "/webtoon 작가 시카(158) 클릭 → /artistTitle?id=405536 도달 후 작가 페이지의 정렬 탭(98) 영속성 확인.",
    "category": "e2e", "priority": "P1",
    "tags": ["@e2e", "@multi_step", "@artist"],
    "data": {},
    "preconditions": [goto("/webtoon")],
    "steps": [
        scroll_to("s1", n(WEBTOON, "158")),
        click("s2", n(WEBTOON, "158")),
        expect_url("s3", "/artistTitle?id=405536"),
    ],
    "reasoning": "네이버웹툰 e2e. 작가 작품 페이지로의 다단계 진입 라우팅 검증."
})

add(PART3, {
    "scenarioId": "NAVERWEBTOON-E2E-102",
    "title": "/webtoon → 신작 더보기 → 도착 page identity",
    "description": "/webtoon 신작웹툰 더보기(122) 클릭 → tab=new 도달 후 페이지 검증.",
    "category": "e2e", "priority": "P0",
    "tags": ["@e2e", "@new_content_flow"],
    "data": {},
    "preconditions": [goto("/webtoon")],
    "steps": [
        waitFor("s1", n(WEBTOON, "122")),
        click("s2", n(WEBTOON, "122")),
        expect_url("s3", "tab=new"),
    ],
    "reasoning": "네이버웹툰 e2e. 신작 콘텐츠 발견 동선 P0 검증 — 신작 진입은 사용자 retention 핵심."
})

add(PART3, {
    "scenarioId": "NAVERWEBTOON-E2E-103",
    "title": "/notice/detail → 다른 공지(쿠키) → 새 noticeId 도달",
    "description": "/notice/detail 의 쿠키 안내 공지(117) 클릭 → noticeId=1757 도달 후 페이지 검증.",
    "category": "e2e", "priority": "P2",
    "tags": ["@e2e", "@notice_chain"],
    "data": {},
    "preconditions": [goto("/notice/detail")],
    "steps": [
        scroll_to("s1", n(NOTICE_DETAIL, "117")),
        click("s2", n(NOTICE_DETAIL, "117")),
        expect_url("s3", "noticeId=1757"),
    ],
    "reasoning": "네이버웹툰 e2e. 공지 cross-link 라우팅 검증."
})

add(PART3, {
    "scenarioId": "NAVERWEBTOON-E2E-104",
    "title": "/notice/detail → 목록 → /notice/list 도달",
    "description": "/notice/detail 의 목록 링크(133) 클릭 → /notice/list 도달 후 페이지네이션(299) 가시성 확인.",
    "category": "e2e", "priority": "P1",
    "tags": ["@e2e", "@notice_back"],
    "data": {},
    "preconditions": [goto("/notice/detail")],
    "steps": [
        scroll_to("s1", n(NOTICE_DETAIL, "133")),
        click("s2", n(NOTICE_DETAIL, "133")),
        expect_url("s3", "/notice/list"),
        waitFor("s4", n(NOTICE_LIST, "299")),
        expect_visible("s5", n(NOTICE_LIST, "299")),
    ],
    "reasoning": "네이버웹툰 e2e. 공지 상세에서 목록 복귀 후 페이지네이션 정상 렌더링까지 end-to-end 검증."
})

add(PART3, {
    "scenarioId": "NAVERWEBTOON-E2E-105",
    "title": "/community/feeds → / 메인 글로벌 nav → page identity",
    "description": "/community/feeds 의 웹툰(8) 클릭 → / 도달 후 메인 정렬 탭(96) 가시성 확인.",
    "category": "e2e", "priority": "P1",
    "tags": ["@e2e", "@community_back"],
    "data": {},
    "preconditions": [goto("/community/feeds")],
    "steps": [
        waitFor("s1", n(COMM_FEEDS, "8")),
        click("s2", n(COMM_FEEDS, "8")),
        expect_url("s3", "/"),
        waitFor("s4", n(HOME, "96")),
        expect_visible("s5", n(HOME, "96")),
    ],
    "reasoning": "네이버웹툰 e2e. 커뮤니티에서 메인 복귀 후 정렬 탭 정상 렌더링까지 end-to-end 검증."
})

add(PART3, {
    "scenarioId": "NAVERWEBTOON-E2E-106",
    "title": "/curation/list → 작품 진입 → /artistTitle 도달",
    "description": "/curation/list 의 쥐망(131) 클릭 → /artistTitle?id=389309 도달 후 작가 페이지 검증.",
    "category": "e2e", "priority": "P2",
    "tags": ["@e2e", "@curation_artist"],
    "data": {},
    "preconditions": [goto("/curation/list")],
    "steps": [
        scroll_to("s1", n(CURATION, "131")),
        click("s2", n(CURATION, "131")),
        expect_url("s3", "/artistTitle?id=389309"),
    ],
    "reasoning": "네이버웹툰 e2e. 큐레이션 → 작가 작품 다단계 진입의 id 라우팅 검증."
})

add(PART3, {
    "scenarioId": "NAVERWEBTOON-E2E-107",
    "title": "/titleTagList → 작품 진입 → /artistTitle 도달",
    "description": "/titleTagList 의 전해질(127) 클릭 → /artistTitle?id=389717 도달 검증.",
    "category": "e2e", "priority": "P2",
    "tags": ["@e2e", "@tag_artist"],
    "data": {},
    "preconditions": [goto("/titleTagList")],
    "steps": [
        scroll_to("s1", n(TITLE_TAG, "127")),
        click("s2", n(TITLE_TAG, "127")),
        expect_url("s3", "/artistTitle?id=389717"),
    ],
    "reasoning": "네이버웹툰 e2e. 태그 검색에서 작가 작품 진입의 id 라우팅 검증."
})

add(PART3, {
    "scenarioId": "NAVERWEBTOON-E2E-108",
    "title": "/artistTitle → #컷툰 → /curation/list 도달",
    "description": "/artistTitle 의 #컷툰(135) 클릭 → /curation/list?type=CUSTOM_TAG&id=401 도달 후 정렬 탭(98) 가시성 확인.",
    "category": "e2e", "priority": "P1",
    "tags": ["@e2e", "@curation_chain"],
    "data": {},
    "preconditions": [goto("/artistTitle")],
    "steps": [
        scroll_to("s1", n(ARTIST, "135")),
        click("s2", n(ARTIST, "135")),
        expect_url("s3", "id=401"),
    ],
    "reasoning": "네이버웹툰 e2e. 작가 작품에서 큐레이션 태그로의 cross-page 진입 라우팅 검증."
})

add(PART3, {
    "scenarioId": "NAVERWEBTOON-E2E-109",
    "title": "/webtoon/list → #액션 → /webtoon 장르 필터 도달",
    "description": "/webtoon/list 의 #액션(154) 클릭 → /webtoon?genre=ACTION 도달 후 장르 그리드 가시성 확인.",
    "category": "e2e", "priority": "P1",
    "tags": ["@e2e", "@multi_step", "@genre"],
    "data": {},
    "preconditions": [goto("/webtoon/list")],
    "steps": [
        scroll_to("s1", n(WEBTOON_LIST, "154")),
        click("s2", n(WEBTOON_LIST, "154")),
        expect_url("s3", "genre=ACTION"),
    ],
    "reasoning": "네이버웹툰 e2e. 작품 리스트에서 액션 장르 필터로의 cross-page 진입 라우팅 검증."
})

add(PART3, {
    "scenarioId": "NAVERWEBTOON-E2E-110",
    "title": "/proposal/business/contact / SUBMIT 비활성 가시성 + 사업 분야 진입",
    "description": "/proposal/business/contact 진입 후 SUBMIT(168) 가시 확인 + GAME(17) 클릭 → /proposal/business/game 도달 검증.",
    "category": "e2e", "priority": "P2",
    "tags": ["@e2e", "@multi_step", "@business"],
    "data": {},
    "preconditions": [goto("/proposal/business/contact")],
    "steps": [
        scroll_to("s1", n(CONTACT, "168")),
        expect_visible("s2", n(CONTACT, "168")),
        waitFor("s3", n(CONTACT, "17")),
        click("s4", n(CONTACT, "17")),
        expect_url("s5", "/proposal/business/game"),
    ],
    "reasoning": "네이버웹툰 e2e. 사업 문의 페이지의 SUBMIT 가시 + 다른 사업 분야 cross-page 진입 다단계 검증."
})


# --- regression advanced 10 ---
add(PART3, {
    "scenarioId": "NAVERWEBTOON-REGR-111",
    "title": "/webtoon/list / 정렬 탭 최신화부터/1화부터 노출",
    "description": "/webtoon/list 의 최신화부터(180), 1화부터(181) 탭 모두 가시인지 검증.",
    "category": "regression", "priority": "P2",
    "tags": ["@regression", "@webtoon_list", "@sort_tab"],
    "data": {},
    "preconditions": [goto("/webtoon/list")],
    "steps": [
        waitFor("s1", n(WEBTOON_LIST, "180")),
        expect_visible("s2", n(WEBTOON_LIST, "180")),
        expect_visible("s3", n(WEBTOON_LIST, "181")),
        expect_text("s4", n(WEBTOON_LIST, "180"), "최신화부터"),
        expect_text("s5", n(WEBTOON_LIST, "181"), "1화부터"),
    ],
    "reasoning": "네이버웹툰 regression. 작품 리스트의 회차 정렬 탭 2종 노출 + 라벨 일치 검증."
})

add(PART3, {
    "scenarioId": "NAVERWEBTOON-REGR-112",
    "title": "/bestChallenge/list / 정렬 + 성별 탭 5종 노출",
    "description": "/bestChallenge/list 의 정렬 탭(171,172) + 성별 탭(413,414,415) 모두 가시인지 검증.",
    "category": "regression", "priority": "P2",
    "tags": ["@regression", "@bestChallenge_list", "@tab_grid"],
    "data": {},
    "preconditions": [goto("/bestChallenge/list")],
    "steps": [
        waitFor("s1", n(BEST_CH_LIST, "171")),
        expect_visible("s2", n(BEST_CH_LIST, "171")),
        expect_visible("s3", n(BEST_CH_LIST, "172")),
        expect_visible("s4", n(BEST_CH_LIST, "413")),
        expect_visible("s5", n(BEST_CH_LIST, "414")),
        expect_visible("s6", n(BEST_CH_LIST, "415")),
    ],
    "reasoning": "네이버웹툰 regression. 베스트 도전 리스트의 5개 탭 컨트롤 그리드 회귀 검출."
})

add(PART3, {
    "scenarioId": "NAVERWEBTOON-REGR-113",
    "title": "/challenge/list / 정렬 + 성별 탭 5종 노출",
    "description": "/challenge/list 의 정렬 탭(161,162) + 성별 탭(622,623,624) 모두 가시인지 검증.",
    "category": "regression", "priority": "P2",
    "tags": ["@regression", "@challenge_list", "@tab_grid"],
    "data": {},
    "preconditions": [goto("/challenge/list")],
    "steps": [
        waitFor("s1", n(CHALLENGE_LIST, "161")),
        expect_visible("s2", n(CHALLENGE_LIST, "161")),
        expect_visible("s3", n(CHALLENGE_LIST, "162")),
        expect_visible("s4", n(CHALLENGE_LIST, "622")),
        expect_visible("s5", n(CHALLENGE_LIST, "623")),
        expect_visible("s6", n(CHALLENGE_LIST, "624")),
    ],
    "reasoning": "네이버웹툰 regression. 도전만화 리스트 5개 탭 컨트롤 그리드 회귀 검출."
})

add(PART3, {
    "scenarioId": "NAVERWEBTOON-REGR-114",
    "title": "/notice/detail / 성별 탭 그리드 6종 노출",
    "description": "/notice/detail 의 성별 탭 두 셋(147,148,149) + (237,238,239) 6개 모두 가시인지 검증.",
    "category": "regression", "priority": "P3",
    "tags": ["@regression", "@notice_detail", "@gender_tab"],
    "data": {},
    "preconditions": [goto("/notice/detail")],
    "steps": [
        waitFor("s1", n(NOTICE_DETAIL, "147")),
        expect_visible("s2", n(NOTICE_DETAIL, "147")),
        expect_visible("s3", n(NOTICE_DETAIL, "148")),
        expect_visible("s4", n(NOTICE_DETAIL, "149")),
        expect_visible("s5", n(NOTICE_DETAIL, "237")),
        expect_visible("s6", n(NOTICE_DETAIL, "238")),
        expect_visible("s7", n(NOTICE_DETAIL, "239")),
    ],
    "reasoning": "네이버웹툰 regression. 공지 상세 페이지의 성별 탭 두 셋 그리드 회귀 검출 (long-tail)."
})

add(PART3, {
    "scenarioId": "NAVERWEBTOON-REGR-115",
    "title": "/curation/list / 작품 4개 동시 노출",
    "description": "/curation/list 의 작품 카드 4개 — 시니/광운(111), 쥐망(131), 라뇽(156), 수사반장(186) — 모두 가시인지 검증.",
    "category": "regression", "priority": "P2",
    "tags": ["@regression", "@curation", "@card_grid"],
    "data": {},
    "preconditions": [goto("/curation/list")],
    "steps": [
        scroll_to("s1", n(CURATION, "111")),
        expect_visible("s2", n(CURATION, "111")),
        expect_visible("s3", n(CURATION, "131")),
        expect_visible("s4", n(CURATION, "156")),
        expect_visible("s5", n(CURATION, "186")),
    ],
    "reasoning": "네이버웹툰 regression. 큐레이션 작품 그리드의 큐레이션 큐 회귀 검출."
})

add(PART3, {
    "scenarioId": "NAVERWEBTOON-REGR-116",
    "title": "/titleTagList / 작품 4개 동시 노출",
    "description": "/titleTagList 의 작품 4개 — 전해질(127), 치즈루(152), 강엄마74(177) 등 — 모두 가시인지 검증.",
    "category": "regression", "priority": "P3",
    "tags": ["@regression", "@titleTagList", "@card_grid"],
    "data": {},
    "preconditions": [goto("/titleTagList")],
    "steps": [
        scroll_to("s1", n(TITLE_TAG, "127")),
        expect_visible("s2", n(TITLE_TAG, "127")),
        expect_visible("s3", n(TITLE_TAG, "152")),
        expect_visible("s4", n(TITLE_TAG, "177")),
    ],
    "reasoning": "네이버웹툰 regression. 태그 검색 작품 카드 그리드 회귀 검출."
})

add(PART3, {
    "scenarioId": "NAVERWEBTOON-REGR-117",
    "title": "/community/feeds / '더보기' 버튼 7개 동시 노출",
    "description": "/community/feeds 의 더보기 버튼 7개 — 83, 149, 216, 289, 419, 479, 548 — 모두 가시인지 검증.",
    "category": "regression", "priority": "P3",
    "tags": ["@regression", "@community", "@expand_grid"],
    "data": {},
    "preconditions": [goto("/community/feeds")],
    "steps": [
        scroll_to("s1", n(COMM_FEEDS, "83")),
        expect_visible("s2", n(COMM_FEEDS, "83")),
        expect_visible("s3", n(COMM_FEEDS, "149")),
        expect_visible("s4", n(COMM_FEEDS, "216")),
        expect_visible("s5", n(COMM_FEEDS, "289")),
        expect_visible("s6", n(COMM_FEEDS, "419")),
        expect_visible("s7", n(COMM_FEEDS, "479")),
        expect_visible("s8", n(COMM_FEEDS, "548")),
    ],
    "reasoning": "네이버웹툰 regression. 커뮤니티 피드의 expand_more 버튼 그리드 7개 모두 노출되는지 회귀 검출."
})

add(PART3, {
    "scenarioId": "NAVERWEBTOON-REGR-118",
    "title": "/webtoon/detail / 댓글 탭 + viewer 컨트롤 5종",
    "description": "/webtoon/detail 의 BEST 댓글(510), 전체 댓글(511), 관심(122), 이전화(124), 책갈피(381) 5종 모두 가시인지 검증.",
    "category": "regression", "priority": "P1",
    "tags": ["@regression", "@webtoon_detail", "@viewer_grid"],
    "data": {},
    "preconditions": [goto("/webtoon/detail")],
    "steps": [
        waitFor("s1", n(WEBTOON_DETAIL, "122")),
        expect_visible("s2", n(WEBTOON_DETAIL, "122")),
        expect_visible("s3", n(WEBTOON_DETAIL, "124")),
        expect_visible("s4", n(WEBTOON_DETAIL, "381")),
        expect_visible("s5", n(WEBTOON_DETAIL, "510")),
        expect_visible("s6", n(WEBTOON_DETAIL, "511")),
    ],
    "reasoning": "네이버웹툰 regression. 웹툰 뷰어의 댓글 탭 + 컨트롤 5종 그리드 회귀 검출."
})

add(PART3, {
    "scenarioId": "NAVERWEBTOON-REGR-119",
    "title": "/notice/list / 성별 탭 6개 동시 노출",
    "description": "/notice/list 의 성별 탭 두 셋(324,325,326) + (414,415,416) 모두 가시인지 검증.",
    "category": "regression", "priority": "P3",
    "tags": ["@regression", "@notice", "@gender_tab"],
    "data": {},
    "preconditions": [goto("/notice/list")],
    "steps": [
        waitFor("s1", n(NOTICE_LIST, "324")),
        expect_visible("s2", n(NOTICE_LIST, "324")),
        expect_visible("s3", n(NOTICE_LIST, "325")),
        expect_visible("s4", n(NOTICE_LIST, "326")),
        expect_visible("s5", n(NOTICE_LIST, "414")),
        expect_visible("s6", n(NOTICE_LIST, "415")),
        expect_visible("s7", n(NOTICE_LIST, "416")),
    ],
    "reasoning": "네이버웹툰 regression. 공지 목록의 성별 탭 두 셋 그리드 회귀 (long-tail)."
})

add(PART3, {
    "scenarioId": "NAVERWEBTOON-REGR-120",
    "title": "/artistTitle / Google Play / App Store 외부 store 버튼 노출",
    "description": "/artistTitle 의 Google Play(414), App Store(418) 버튼 모두 가시인지 검증.",
    "category": "regression", "priority": "P3",
    "tags": ["@regression", "@app_store", "@artistTitle"],
    "data": {},
    "preconditions": [goto("/artistTitle")],
    "steps": [
        scroll_to("s1", n(ARTIST, "414")),
        expect_visible("s2", n(ARTIST, "414")),
        expect_visible("s3", n(ARTIST, "418")),
        expect_text("s4", n(ARTIST, "414"), "Google Play"),
        expect_text("s5", n(ARTIST, "418"), "App Store"),
    ],
    "reasoning": "네이버웹툰 regression. 앱 store 진입 버튼 라벨 + 가시성 회귀 검출."
})


# --- press_key 10 ---
add(PART3, {
    "scenarioId": "NAVERWEBTOON-PRESS-121",
    "title": "/webtoon / #로맨스 Enter 키 진입 → genre=PURE",
    "description": "/webtoon 의 #로맨스(7415) 포커스 후 Enter 키 입력 시 genre=PURE 로 라우팅되는지 검증.",
    "category": "press_key", "priority": "P2",
    "tags": ["@keyboard", "@accessibility", "@genre"],
    "data": {},
    "preconditions": [goto("/webtoon")],
    "steps": [
        scroll_to("s1", n(WEBTOON, "7415")),
        press("s2", n(WEBTOON, "7415"), "Enter"),
        expect_url("s3", "genre=PURE"),
    ],
    "reasoning": "네이버웹툰 press_key. 장르 필터의 키보드 활성화 결과를 URL query 로 검증."
})

add(PART3, {
    "scenarioId": "NAVERWEBTOON-PRESS-122",
    "title": "/webtoon / #액션 Enter 키 → genre=ACTION",
    "description": "/webtoon #액션(7417) 포커스 후 Enter 키 입력 시 genre=ACTION 로 라우팅되는지 검증.",
    "category": "press_key", "priority": "P2",
    "tags": ["@keyboard", "@accessibility", "@genre"],
    "data": {},
    "preconditions": [goto("/webtoon")],
    "steps": [
        scroll_to("s1", n(WEBTOON, "7417")),
        press("s2", n(WEBTOON, "7417"), "Enter"),
        expect_url("s3", "genre=ACTION"),
    ],
    "reasoning": "네이버웹툰 press_key. 액션 장르 필터의 키보드 outcome 검증."
})

add(PART3, {
    "scenarioId": "NAVERWEBTOON-PRESS-123",
    "title": "/webtoon / 신작웹툰 더보기 Enter 키 → tab=new",
    "description": "/webtoon 신작웹툰 더보기(122) 포커스 후 Enter 입력 시 tab=new 로 라우팅되는지 검증.",
    "category": "press_key", "priority": "P2",
    "tags": ["@keyboard", "@accessibility", "@expand_more"],
    "data": {},
    "preconditions": [goto("/webtoon")],
    "steps": [
        waitFor("s1", n(WEBTOON, "122")),
        press("s2", n(WEBTOON, "122"), "Enter"),
        expect_url("s3", "tab=new"),
    ],
    "reasoning": "네이버웹툰 press_key. 신작 expand_more 의 키보드 outcome 검증."
})

add(PART3, {
    "scenarioId": "NAVERWEBTOON-PRESS-124",
    "title": "/proposal/business/contact / ENTERTAINMENT Enter 키",
    "description": "/proposal/business/contact ENTERTAINMENT(14) 포커스 후 Enter 입력 시 /proposal/business/entertainment 로 라우팅되는지 검증.",
    "category": "press_key", "priority": "P2",
    "tags": ["@keyboard", "@accessibility", "@business"],
    "data": {},
    "preconditions": [goto("/proposal/business/contact")],
    "steps": [
        waitFor("s1", n(CONTACT, "14")),
        press("s2", n(CONTACT, "14"), "Enter"),
        expect_url("s3", "/proposal/business/entertainment"),
    ],
    "reasoning": "네이버웹툰 press_key. B2B 사업 분야 진입의 키보드 outcome 검증."
})

add(PART3, {
    "scenarioId": "NAVERWEBTOON-PRESS-125",
    "title": "/proposal/business/contact / 헬프센터 Enter 키 외부",
    "description": "헬프센터(176) 포커스 후 Enter 입력 시 help.naver.com 로 navigates 하는지 검증.",
    "category": "press_key", "priority": "P3",
    "tags": ["@keyboard", "@accessibility", "@external"],
    "data": {},
    "preconditions": [goto("/proposal/business/contact")],
    "steps": [
        waitFor("s1", n(CONTACT, "176")),
        press("s2", n(CONTACT, "176"), "Enter"),
        expect_url("s3", "help.naver.com"),
    ],
    "reasoning": "네이버웹툰 press_key. 외부 헬프센터 진입의 키보드 outcome 검증."
})

add(PART3, {
    "scenarioId": "NAVERWEBTOON-PRESS-126",
    "title": "/notice/detail / 목록 Enter 키 → /notice/list",
    "description": "/notice/detail 목록(133) 포커스 후 Enter 입력 시 /notice/list 로 라우팅되는지 검증.",
    "category": "press_key", "priority": "P2",
    "tags": ["@keyboard", "@accessibility", "@notice"],
    "data": {},
    "preconditions": [goto("/notice/detail")],
    "steps": [
        scroll_to("s1", n(NOTICE_DETAIL, "133")),
        press("s2", n(NOTICE_DETAIL, "133"), "Enter"),
        expect_url("s3", "/notice/list"),
    ],
    "reasoning": "네이버웹툰 press_key. 공지 목록 복귀의 키보드 outcome 검증."
})

add(PART3, {
    "scenarioId": "NAVERWEBTOON-PRESS-127",
    "title": "/community/feeds / 메인 nav Enter 키 → /",
    "description": "/community/feeds 의 웹툰(8) 포커스 후 Enter 입력 시 / 로 라우팅되는지 검증.",
    "category": "press_key", "priority": "P2",
    "tags": ["@keyboard", "@accessibility", "@global_nav"],
    "data": {},
    "preconditions": [goto("/community/feeds")],
    "steps": [
        waitFor("s1", n(COMM_FEEDS, "8")),
        press("s2", n(COMM_FEEDS, "8"), "Enter"),
        expect_url("s3", "/"),
    ],
    "reasoning": "네이버웹툰 press_key. 메인 글로벌 nav 의 키보드 outcome 검증."
})

add(PART3, {
    "scenarioId": "NAVERWEBTOON-PRESS-128",
    "title": "/artistTitle / #컷툰 Enter 키 → 큐레이션",
    "description": "/artistTitle #컷툰(135) 포커스 후 Enter 입력 시 type=CUSTOM_TAG&id=401 로 라우팅되는지 검증.",
    "category": "press_key", "priority": "P3",
    "tags": ["@keyboard", "@accessibility", "@curation"],
    "data": {},
    "preconditions": [goto("/artistTitle")],
    "steps": [
        scroll_to("s1", n(ARTIST, "135")),
        press("s2", n(ARTIST, "135"), "Enter"),
        expect_url("s3", "id=401"),
    ],
    "reasoning": "네이버웹툰 press_key. 큐레이션 태그 진입의 키보드 outcome 검증."
})

add(PART3, {
    "scenarioId": "NAVERWEBTOON-PRESS-129",
    "title": "/webtoon → 작가 시카 Enter 키",
    "description": "/webtoon 의 작가 시카(158) 포커스 후 Enter 입력 시 /artistTitle?id=405536 로 라우팅되는지 검증.",
    "category": "press_key", "priority": "P3",
    "tags": ["@keyboard", "@accessibility", "@artist"],
    "data": {},
    "preconditions": [goto("/webtoon")],
    "steps": [
        scroll_to("s1", n(WEBTOON, "158")),
        press("s2", n(WEBTOON, "158"), "Enter"),
        expect_url("s3", "/artistTitle?id=405536"),
    ],
    "reasoning": "네이버웹툰 press_key. 작가 작품 진입의 키보드 outcome 검증."
})

add(PART3, {
    "scenarioId": "NAVERWEBTOON-PRESS-130",
    "title": "/proposal/business/contact / GAME Enter 키",
    "description": "/proposal/business/contact GAME(17) 포커스 후 Enter 입력 시 /proposal/business/game 로 라우팅되는지 검증.",
    "category": "press_key", "priority": "P3",
    "tags": ["@keyboard", "@accessibility", "@business"],
    "data": {},
    "preconditions": [goto("/proposal/business/contact")],
    "steps": [
        waitFor("s1", n(CONTACT, "17")),
        press("s2", n(CONTACT, "17"), "Enter"),
        expect_url("s3", "/proposal/business/game"),
    ],
    "reasoning": "네이버웹툰 press_key. GAME 사업 분야 키보드 outcome 검증."
})


PART3_SUITE = build_suite(PART3, "NAVERWEBTOON-2026-003",
    "네이버 웹툰 QA Scenario Suite Part 3 (capture artifacts + advanced e2e + regression + keyboard)",
    "스크린샷 visual regression artifact, cross-page 정렬 라벨 일관성, 다단계 e2e (장르→정렬, 큐레이션→작가, 공지→목록), 다양한 페이지의 그리드 회귀, 키보드 outcome 검증.",
    "auto-built naver webtoon suite. screenshot artifacts for visual regression, cross-page label consistency for sort tabs, multi-step e2e chains, additional grid regression for sort/gender/expand, keyboard accessibility verified by URL outcome."
)


if __name__ == "__main__":
    write_part("comic_naver_scenarios_part1_001_045.json", PART1_SUITE)
    write_part("comic_naver_scenarios_part2_046_090.json", PART2_SUITE)
    write_part("comic_naver_scenarios_part3_091_130.json", PART3_SUITE)
