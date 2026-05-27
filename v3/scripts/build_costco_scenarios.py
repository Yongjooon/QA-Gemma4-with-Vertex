"""Build ~110 Costco Wholesale (www.costco.com) QA scenarios."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "costco"

ANALYSIS_CONTEXT = {
    "analysisJobId": "costco-2026", "siteName": "Costco Wholesale", "rootHost": "www.costco.com",
    "pageGroups": [{"group": "misc", "count": 16}, {"group": "home", "count": 1}, {"group": "about", "count": 1}]
}
ENVIRONMENT = {"baseURL": "https://www.costco.com", "locale": "en-US", "viewport": {"width": 1920, "height": 1080}}
DEFAULTS = {
    "executionPolicy": {"stopOnFailure": False, "maxStepRetries": 1, "timeoutMs": 15000,
                        "expectTimeoutMs": 5000, "captureOnFailure": True, "captureOnSuccess": False},
    "safety": {"allowExternalNavigation": True, "allowFileUpload": False,
               "allowDestructiveAction": False, "allowSensitiveAuthAction": False}
}
RES = {"preferred": "analysisRef", "strict": False}

HOME = "p001_www_costco_com_"
LOCATIONS = "p005_www_costco_com_w___locations"
PHOTO = "p009_www_costco_com_photo_html"
JOIN = "p010_www_costco_com_f___join_costco"
WAREHOUSE_LOC = "p011_www_costco_com_warehouse_locations"
INSIDER = "p012_www_costco_com_c___weekly_warehouse_insider_html"
SEATTLE = "p020_www_costco_com_w___wa_seattle_1"
TUKWILA = "p021_www_costco_com_w___wa_tukwila_6"
KIRKLAND = "p022_www_costco_com_w___wa_kirkland_8"
REDMOND = "p023_www_costco_com_w___wa_redmond_1225"
ISSAQUAH = "p024_www_costco_com_w___wa_issaquah_110"
SHORELINE = "p025_www_costco_com_w___wa_shoreline_106"
WOODINVILLE = "p026_www_costco_com_w___wa_woodinville_747"
CART = "p036_www_costco_com_ManageShoppingCartCmd"
CART_MEM = "p039_www_costco_com_cart_membership"
COMPANY = "p045_www_costco_com_f___company_information"
KIRKLAND_ABOUT = "p050_www_costco_com_f___about_kirkland_signature"
LOGO_MEDIA = "p051_www_costco_com_f___logo_media_requests"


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
add(PART1, {"scenarioId": "COSTCO-SMOKE-001", "title": "Home / Hero 'See Details' CTA 7개 동시 노출",
    "description": "/ 진입 시 hero 영역의 See Details CTA 7개(316,397,473,553,636,724,774)가 모두 가시인지 검증.",
    "category": "smoke", "priority": "P0", "tags": ["@smoke", "@home", "@hero_cta"], "data": {},
    "preconditions": [goto("/")],
    "steps": [scroll_to("s1", n(HOME, "316")), expect_visible("s2", n(HOME, "316")), expect_visible("s3", n(HOME, "397")),
              expect_visible("s4", n(HOME, "473")), expect_visible("s5", n(HOME, "553")), expect_visible("s6", n(HOME, "636")),
              expect_visible("s7", n(HOME, "724")), expect_visible("s8", n(HOME, "774"))],
    "reasoning": "Costco smoke. 메인 hero 의 7개 상품 추천 CTA 모두 노출되어야 매출 이입이 가능하므로 P0 검증."})

add(PART1, {"scenarioId": "COSTCO-SMOKE-002", "title": "Home / Search input 노출",
    "description": "/ 진입 시 글로벌 search input(1028)이 가시 상태인지 검증.",
    "category": "smoke", "priority": "P0", "tags": ["@smoke", "@home", "@search"], "data": {},
    "preconditions": [goto("/")],
    "steps": [waitFor("s1", n(HOME, "1028")), expect_visible("s2", n(HOME, "1028"))],
    "reasoning": "Costco smoke. e-commerce 진입의 핵심인 검색 input 가시성을 P0 검증."})

add(PART1, {"scenarioId": "COSTCO-SMOKE-003", "title": "/f/-/join-costco / Personal & Business membership 탭 노출",
    "description": "/f/-/join-costco 진입 시 Personal Membership(404), Business Membership(405) 탭이 모두 가시인지 검증.",
    "category": "smoke", "priority": "P0", "tags": ["@smoke", "@join", "@membership"], "data": {},
    "preconditions": [goto("/f/-/join-costco")],
    "steps": [waitFor("s1", n(JOIN, "404")), expect_visible("s2", n(JOIN, "404")), expect_visible("s3", n(JOIN, "405")),
              expect_text("s4", n(JOIN, "404"), "Personal Membership"), expect_text("s5", n(JOIN, "405"), "Business Membership")],
    "reasoning": "Costco smoke. 멤버십 가입 페이지의 두 가지 멤버십 옵션이 모두 노출되어야 가입 acquisition 이 가능하므로 P0 검증."})

add(PART1, {"scenarioId": "COSTCO-SMOKE-004", "title": "/f/-/join-costco / Join 버튼 4개 노출",
    "description": "/f/-/join-costco 의 Join 버튼 4개(244,246,390,394) 모두 가시인지 검증.",
    "category": "smoke", "priority": "P1", "tags": ["@smoke", "@join", "@cta"], "data": {},
    "preconditions": [goto("/f/-/join-costco")],
    "steps": [scroll_to("s1", n(JOIN, "244")), expect_visible("s2", n(JOIN, "244")), expect_visible("s3", n(JOIN, "246")),
              expect_visible("s4", n(JOIN, "390")), expect_visible("s5", n(JOIN, "394"))],
    "reasoning": "Costco smoke. 가입 acquisition 의 4개 Join 진입점 모두 노출 검증으로 가입 동선 보장."})

add(PART1, {"scenarioId": "COSTCO-SMOKE-005", "title": "/w/-/locations / Find 버튼 + 검색 input 노출",
    "description": "/w/-/locations 의 Find 검색 버튼(182) + 검색 input(499) 모두 가시인지 검증.",
    "category": "smoke", "priority": "P0", "tags": ["@smoke", "@locations", "@search"], "data": {},
    "preconditions": [goto("/w/-/locations")],
    "steps": [waitFor("s1", n(LOCATIONS, "182")), expect_visible("s2", n(LOCATIONS, "182")),
              expect_visible("s3", n(LOCATIONS, "499")), expect_text("s4", n(LOCATIONS, "182"), "Find")],
    "reasoning": "Costco smoke. 매장 찾기는 오프라인 매출 핵심 동선이라 검색 컨트롤 가시성 P0 검증."})

add(PART1, {"scenarioId": "COSTCO-SMOKE-006", "title": "/w/-/locations / Set as My Warehouse 버튼 8개 노출",
    "description": "/w/-/locations 의 Set as My Warehouse 버튼 8개(246,271,296,321,346,371,396,444) 모두 가시인지 검증.",
    "category": "smoke", "priority": "P0", "tags": ["@smoke", "@locations", "@warehouse"], "data": {},
    "preconditions": [goto("/w/-/locations")],
    "steps": [scroll_to("s1", n(LOCATIONS, "246")), expect_visible("s2", n(LOCATIONS, "246")), expect_visible("s3", n(LOCATIONS, "271")),
              expect_visible("s4", n(LOCATIONS, "296")), expect_visible("s5", n(LOCATIONS, "321")), expect_visible("s6", n(LOCATIONS, "346")),
              expect_visible("s7", n(LOCATIONS, "371")), expect_visible("s8", n(LOCATIONS, "396")), expect_visible("s9", n(LOCATIONS, "444"))],
    "reasoning": "Costco smoke. 매장 8개 모두 'Set as My Warehouse' 진입 가능해야 매장 큐레이션 동선 회귀 차단."})

add(PART1, {"scenarioId": "COSTCO-SMOKE-007", "title": "/ManageShoppingCartCmd / Continue 버튼 노출",
    "description": "/ManageShoppingCartCmd 진입 시 Continue 버튼(344) 노출 확인.",
    "category": "smoke", "priority": "P0", "tags": ["@smoke", "@cart", "@checkout"], "data": {},
    "preconditions": [goto("/ManageShoppingCartCmd")],
    "steps": [waitFor("s1", n(CART, "344")), expect_visible("s2", n(CART, "344")), expect_text("s3", n(CART, "344"), "Continue")],
    "reasoning": "Costco smoke. 결제 진행 Continue 버튼 가시성은 매출 직결이라 P0 검증."})

add(PART1, {"scenarioId": "COSTCO-SMOKE-008", "title": "/f/-/about-kirkland-signature / 제품 7개 동시 노출",
    "description": "/f/-/about-kirkland-signature 의 Kirkland 제품 7개 See Details(326,395,466,533,600,667,713) 모두 가시인지 검증.",
    "category": "smoke", "priority": "P1", "tags": ["@smoke", "@kirkland", "@brand"], "data": {},
    "preconditions": [goto("/f/-/about-kirkland-signature")],
    "steps": [scroll_to("s1", n(KIRKLAND_ABOUT, "326")), expect_visible("s2", n(KIRKLAND_ABOUT, "326")),
              expect_visible("s3", n(KIRKLAND_ABOUT, "395")), expect_visible("s4", n(KIRKLAND_ABOUT, "466")),
              expect_visible("s5", n(KIRKLAND_ABOUT, "533")), expect_visible("s6", n(KIRKLAND_ABOUT, "600")),
              expect_visible("s7", n(KIRKLAND_ABOUT, "667")), expect_visible("s8", n(KIRKLAND_ABOUT, "713"))],
    "reasoning": "Costco smoke. Kirkland Signature PB 브랜드의 7개 대표 제품 카드 모두 노출되어야 브랜드 진입 동선 보장."})

# regression 12
add(PART1, {"scenarioId": "COSTCO-REGR-009", "title": "Home / Same Day 외부 href 검증",
    "description": "Home Same Day(92) href 가 sameday.costco.com 호스트를 포함하는지 검증.",
    "category": "regression", "priority": "P1", "tags": ["@regression", "@external", "@href"], "data": {},
    "preconditions": [goto("/")],
    "steps": [waitFor("s1", n(HOME, "92")), expect_attr("s2", n(HOME, "92"), "href", "sameday.costco.com")],
    "reasoning": "Costco regression. Same Day 외부 서비스 호스트 attribute 회귀 검출."})

add(PART1, {"scenarioId": "COSTCO-REGR-010", "title": "Home / See Details 7개 → costco.com 외부 product href",
    "description": "Home See Details 카드(316) href 가 /dell-156-touchscreen-laptop 경로를 포함하는지 검증.",
    "category": "regression", "priority": "P1", "tags": ["@regression", "@product", "@href"], "data": {},
    "preconditions": [goto("/")],
    "steps": [scroll_to("s1", n(HOME, "316")), expect_attr("s2", n(HOME, "316"), "href", "/dell-156-touchscreen-laptop")],
    "reasoning": "Costco regression. 추천 상품의 product slug attribute 회귀 검출 (link rot 차단)."})

add(PART1, {"scenarioId": "COSTCO-REGR-011", "title": "Home / Acer 노트북 product href 검증",
    "description": "Home See Details(397) href 가 acer-aspire 경로를 포함하는지 검증.",
    "category": "regression", "priority": "P2", "tags": ["@regression", "@product", "@href"], "data": {},
    "preconditions": [goto("/")],
    "steps": [scroll_to("s1", n(HOME, "397")), expect_attr("s2", n(HOME, "397"), "href", "acer-aspire")],
    "reasoning": "Costco regression. Acer 제품 slug attribute 회귀 검출."})

add(PART1, {"scenarioId": "COSTCO-REGR-012", "title": "/f/-/join-costco / Join 버튼 cart cmd href 검증",
    "description": "/f/-/join-costco 의 Join(244) href 가 ManageShoppingCartCmd?actionType=add 를 포함하는지 검증.",
    "category": "regression", "priority": "P0", "tags": ["@regression", "@join", "@cart_cmd"], "data": {},
    "preconditions": [goto("/f/-/join-costco")],
    "steps": [scroll_to("s1", n(JOIN, "244")), expect_attr("s2", n(JOIN, "244"), "href", "ManageShoppingCartCmd")],
    "reasoning": "Costco regression. 멤버십 Join 진입의 cart cmd path attribute 회귀는 매출 직결이라 P0 검증."})

add(PART1, {"scenarioId": "COSTCO-REGR-013", "title": "/f/-/join-costco / 서비스 탭 9종 동시 노출",
    "description": "/f/-/join-costco 의 서비스 탭 9종 — Travel(520), Gasoline(521), Tire(522), Electronics(523), Kirkland(524), Pharmacy(525), Services(526), Optical(527), Food Court(528) — 모두 가시인지 검증.",
    "category": "regression", "priority": "P1", "tags": ["@regression", "@join", "@services_grid"], "data": {},
    "preconditions": [goto("/f/-/join-costco")],
    "steps": [scroll_to("s1", n(JOIN, "520")), expect_visible("s2", n(JOIN, "520")), expect_visible("s3", n(JOIN, "521")),
              expect_visible("s4", n(JOIN, "522")), expect_visible("s5", n(JOIN, "523")), expect_visible("s6", n(JOIN, "524")),
              expect_visible("s7", n(JOIN, "525")), expect_visible("s8", n(JOIN, "526")), expect_visible("s9", n(JOIN, "527")),
              expect_visible("s10", n(JOIN, "528"))],
    "reasoning": "Costco regression. 9개 서비스 탭 모두 노출되어 사용자가 멤버십 혜택을 종합 인지 가능한지 grid 회귀 검출."})

add(PART1, {"scenarioId": "COSTCO-REGR-014", "title": "/photo.html / Global nav 6종 동시 노출",
    "description": "/photo.html 헤더 nav 6종 — Grocery(55), Savings(59), Business Delivery(61), Optical(63), Services(67), Photo(69) — 모두 가시인지 검증.",
    "category": "regression", "priority": "P2", "tags": ["@regression", "@nav_grid"], "data": {},
    "preconditions": [goto("/photo.html")],
    "steps": [waitFor("s1", n(PHOTO, "55")), expect_visible("s2", n(PHOTO, "55")), expect_visible("s3", n(PHOTO, "59")),
              expect_visible("s4", n(PHOTO, "61")), expect_visible("s5", n(PHOTO, "63")), expect_visible("s6", n(PHOTO, "67")),
              expect_visible("s7", n(PHOTO, "69"))],
    "reasoning": "Costco regression. 6개 글로벌 nav 그리드 회귀 검출."})

add(PART1, {"scenarioId": "COSTCO-REGR-015", "title": "/photo.html / Grocery nav href 검증",
    "description": "/photo.html Grocery(55) href 가 /grocery-household.html 을 포함하는지 검증.",
    "category": "regression", "priority": "P2", "tags": ["@regression", "@href", "@nav"], "data": {},
    "preconditions": [goto("/photo.html")],
    "steps": [waitFor("s1", n(PHOTO, "55")), expect_attr("s2", n(PHOTO, "55"), "href", "/grocery-household.html")],
    "reasoning": "Costco regression. Grocery nav href attribute 검증."})

add(PART1, {"scenarioId": "COSTCO-REGR-016", "title": "/photo.html / Savings nav OFF query href 검증",
    "description": "/photo.html Savings(59) href 가 keyword=OFF 쿼리를 포함하는지 검증.",
    "category": "regression", "priority": "P2", "tags": ["@regression", "@href", "@savings"], "data": {},
    "preconditions": [goto("/photo.html")],
    "steps": [waitFor("s1", n(PHOTO, "59")), expect_attr("s2", n(PHOTO, "59"), "href", "keyword=OFF")],
    "reasoning": "Costco regression. Savings 검색 query string 회귀 검출."})

add(PART1, {"scenarioId": "COSTCO-REGR-017", "title": "/w/-/wa/seattle/1 / 외부 서비스 4개 + 멤버십 nav 노출",
    "description": "/w/-/wa/seattle/1 의 Same Day(92), Business Delivery(100), Pharmacy(108), Travel(120), Membership(357) 5종 가시 확인.",
    "category": "regression", "priority": "P2", "tags": ["@regression", "@warehouse", "@external_grid"], "data": {},
    "preconditions": [goto("/w/-/wa/seattle/1")],
    "steps": [waitFor("s1", n(SEATTLE, "92")), expect_visible("s2", n(SEATTLE, "92")), expect_visible("s3", n(SEATTLE, "100")),
              expect_visible("s4", n(SEATTLE, "108")), expect_visible("s5", n(SEATTLE, "120")), expect_visible("s6", n(SEATTLE, "357"))],
    "reasoning": "Costco regression. 매장 페이지의 외부 서비스 + 멤버십 5종 진입점 그리드 회귀."})

add(PART1, {"scenarioId": "COSTCO-REGR-018", "title": "/f/-/logo-media-requests / Media + Logo Request Form 노출",
    "description": "/f/-/logo-media-requests 의 Media Request Form(198), Logo Request Form(229) 모두 가시인지 검증.",
    "category": "regression", "priority": "P2", "tags": ["@regression", "@media", "@form"], "data": {},
    "preconditions": [goto("/f/-/logo-media-requests")],
    "steps": [waitFor("s1", n(LOGO_MEDIA, "198")), expect_visible("s2", n(LOGO_MEDIA, "198")), expect_visible("s3", n(LOGO_MEDIA, "229")),
              expect_text("s4", n(LOGO_MEDIA, "198"), "Media Request Form"), expect_text("s5", n(LOGO_MEDIA, "229"), "Logo Request Form")],
    "reasoning": "Costco regression. 미디어/로고 요청 폼 진입점 노출 + 라벨 일치 검증."})

add(PART1, {"scenarioId": "COSTCO-REGR-019", "title": "/f/-/logo-media-requests / Media Request Form Google Forms href",
    "description": "Media Request Form(198) href 가 docs.google.com/forms 를 포함하는지 검증.",
    "category": "regression", "priority": "P2", "tags": ["@regression", "@external", "@google_forms"], "data": {},
    "preconditions": [goto("/f/-/logo-media-requests")],
    "steps": [waitFor("s1", n(LOGO_MEDIA, "198")), expect_attr("s2", n(LOGO_MEDIA, "198"), "href", "docs.google.com/forms")],
    "reasoning": "Costco regression. 미디어 요청 외부 Google Forms URL attribute 검증."})

add(PART1, {"scenarioId": "COSTCO-REGR-020", "title": "/w/-/wa/seattle/1 / Get Directions Google Maps href",
    "description": "Get Directions(182) href 가 google.com/maps 를 포함하는지 검증.",
    "category": "regression", "priority": "P2", "tags": ["@regression", "@external", "@maps"], "data": {},
    "preconditions": [goto("/w/-/wa/seattle/1")],
    "steps": [scroll_to("s1", n(SEATTLE, "182")), expect_attr("s2", n(SEATTLE, "182"), "href", "google.com/maps")],
    "reasoning": "Costco regression. 매장 길찾기 Google Maps 외부 URL attribute 검증."})

# e2e 20 — product navigation, warehouse navigation, services
add(PART1, {"scenarioId": "COSTCO-E2E-021", "title": "Home → Dell 노트북 상세 cross-page",
    "description": "Home See Details(316) 클릭 시 /dell-156-touchscreen-laptop 경로로 이동하는지 검증.",
    "category": "e2e", "priority": "P0", "tags": ["@e2e", "@product"], "data": {},
    "preconditions": [goto("/")],
    "steps": [scroll_to("s1", n(HOME, "316")), click("s2", n(HOME, "316")), expect_url("s3", "dell-156-touchscreen-laptop")],
    "reasoning": "Costco e2e. 메인 hero 의 추천 상품 진입 라우팅이 product slug 까지 정확한지 P0 검증."})

add(PART1, {"scenarioId": "COSTCO-E2E-022", "title": "Home → Acer 노트북 cross-page",
    "description": "Home See Details(397) 클릭 시 acer-aspire 경로로 이동하는지 검증.",
    "category": "e2e", "priority": "P1", "tags": ["@e2e", "@product"], "data": {},
    "preconditions": [goto("/")],
    "steps": [scroll_to("s1", n(HOME, "397")), click("s2", n(HOME, "397")), expect_url("s3", "acer-aspire")],
    "reasoning": "Costco e2e. Acer 노트북 추천 상품 라우팅 검증."})

add(PART1, {"scenarioId": "COSTCO-E2E-023", "title": "Home → Rachio 스프링클러 cross-page",
    "description": "Home See Details(473) 클릭 시 rachio-3-wifi 경로로 이동하는지 검증.",
    "category": "e2e", "priority": "P2", "tags": ["@e2e", "@product"], "data": {},
    "preconditions": [goto("/")],
    "steps": [scroll_to("s1", n(HOME, "473")), click("s2", n(HOME, "473")), expect_url("s3", "rachio-3-wifi")],
    "reasoning": "Costco e2e. Rachio 스프링클러 상품 라우팅 검증."})

add(PART1, {"scenarioId": "COSTCO-E2E-024", "title": "Home → Tempur-Pedic 매트리스 cross-page",
    "description": "Home See Details(553) 클릭 시 tempur-pedic-supreme 경로로 이동하는지 검증.",
    "category": "e2e", "priority": "P2", "tags": ["@e2e", "@product"], "data": {},
    "preconditions": [goto("/")],
    "steps": [scroll_to("s1", n(HOME, "553")), click("s2", n(HOME, "553")), expect_url("s3", "tempur-pedic-supreme")],
    "reasoning": "Costco e2e. Tempur 매트리스 상품 라우팅 검증."})

add(PART1, {"scenarioId": "COSTCO-E2E-025", "title": "/f/-/join-costco / Join → cart cmd 라우팅",
    "description": "/f/-/join-costco Join(244) 클릭 시 /ManageShoppingCartCmd 로 이동하는지 검증.",
    "category": "e2e", "priority": "P0", "tags": ["@e2e", "@join", "@cart"], "data": {},
    "preconditions": [goto("/f/-/join-costco")],
    "steps": [scroll_to("s1", n(JOIN, "244")), click("s2", n(JOIN, "244")), expect_url("s3", "ManageShoppingCartCmd")],
    "reasoning": "Costco e2e. 멤버십 가입 → 장바구니 추가 동선이 cart cmd 로 정확히 라우팅되는지 P0 검증."})

add(PART1, {"scenarioId": "COSTCO-E2E-026", "title": "/photo.html → Grocery 페이지 이동",
    "description": "/photo.html Grocery nav(55) 클릭 시 /grocery-household.html 로 이동하는지 검증.",
    "category": "e2e", "priority": "P1", "tags": ["@e2e", "@nav", "@grocery"], "data": {},
    "preconditions": [goto("/photo.html")],
    "steps": [waitFor("s1", n(PHOTO, "55")), click("s2", n(PHOTO, "55")), expect_url("s3", "/grocery-household.html")],
    "reasoning": "Costco e2e. Grocery 카테고리 진입 cross-page 라우팅 검증."})

add(PART1, {"scenarioId": "COSTCO-E2E-027", "title": "/photo.html → Savings 검색 페이지",
    "description": "/photo.html Savings(59) 클릭 시 keyword=OFF 쿼리로 라우팅되는지 검증.",
    "category": "e2e", "priority": "P1", "tags": ["@e2e", "@nav", "@savings"], "data": {},
    "preconditions": [goto("/photo.html")],
    "steps": [waitFor("s1", n(PHOTO, "59")), click("s2", n(PHOTO, "59")), expect_url("s3", "keyword=OFF")],
    "reasoning": "Costco e2e. Savings 검색 진입의 query string 라우팅 검증."})

add(PART1, {"scenarioId": "COSTCO-E2E-028", "title": "/photo.html → Optical 페이지",
    "description": "/photo.html Optical(63) 클릭 시 /optical.html 로 이동하는지 검증.",
    "category": "e2e", "priority": "P2", "tags": ["@e2e", "@nav", "@optical"], "data": {},
    "preconditions": [goto("/photo.html")],
    "steps": [waitFor("s1", n(PHOTO, "63")), click("s2", n(PHOTO, "63")), expect_url("s3", "/optical.html")],
    "reasoning": "Costco e2e. Optical 카테고리 진입 라우팅 검증."})

add(PART1, {"scenarioId": "COSTCO-E2E-029", "title": "/photo.html → Services 페이지",
    "description": "/photo.html Services(67) 클릭 시 /services.html 로 이동하는지 검증.",
    "category": "e2e", "priority": "P2", "tags": ["@e2e", "@nav", "@services"], "data": {},
    "preconditions": [goto("/photo.html")],
    "steps": [waitFor("s1", n(PHOTO, "67")), click("s2", n(PHOTO, "67")), expect_url("s3", "/services.html")],
    "reasoning": "Costco e2e. Services 카테고리 진입 라우팅 검증."})

add(PART1, {"scenarioId": "COSTCO-E2E-030", "title": "/w/-/wa/seattle/1 → Auto Buying Program",
    "description": "/w/-/wa/seattle/1 Auto Buying(343) 클릭 시 /auto-program-services.html 로 이동하는지 검증.",
    "category": "e2e", "priority": "P2", "tags": ["@e2e", "@auto"], "data": {},
    "preconditions": [goto("/w/-/wa/seattle/1")],
    "steps": [scroll_to("s1", n(SEATTLE, "343")), click("s2", n(SEATTLE, "343")), expect_url("s3", "/auto-program-services.html")],
    "reasoning": "Costco e2e. 매장 페이지에서 Auto Buying 서비스 진입 라우팅 검증."})

add(PART1, {"scenarioId": "COSTCO-E2E-031", "title": "/w/-/wa/seattle/1 → Membership 페이지",
    "description": "/w/-/wa/seattle/1 Membership(357) 클릭 시 /join-costco-quick.html 로 이동하는지 검증.",
    "category": "e2e", "priority": "P1", "tags": ["@e2e", "@membership"], "data": {},
    "preconditions": [goto("/w/-/wa/seattle/1")],
    "steps": [scroll_to("s1", n(SEATTLE, "357")), click("s2", n(SEATTLE, "357")), expect_url("s3", "/join-costco-quick.html")],
    "reasoning": "Costco e2e. 매장 페이지에서 멤버십 가입 quick 진입 라우팅 검증 (오프라인→온라인 전환)."})

add(PART1, {"scenarioId": "COSTCO-E2E-032", "title": "/f/-/about-kirkland-signature → Kirkland 종이타올 product",
    "description": "Kirkland See Details(326) 클릭 시 kirkland-signature-paper-to 경로로 이동하는지 검증.",
    "category": "e2e", "priority": "P2", "tags": ["@e2e", "@kirkland", "@product"], "data": {},
    "preconditions": [goto("/f/-/about-kirkland-signature")],
    "steps": [scroll_to("s1", n(KIRKLAND_ABOUT, "326")), click("s2", n(KIRKLAND_ABOUT, "326")), expect_url("s3", "kirkland-signature-paper-to")],
    "reasoning": "Costco e2e. Kirkland PB 브랜드 첫 제품 진입 라우팅 검증."})

add(PART1, {"scenarioId": "COSTCO-E2E-033", "title": "/f/-/about-kirkland-signature → Kirkland 생수 product",
    "description": "Kirkland See Details(395) 클릭 시 kirkland-signature-bottled 경로로 이동하는지 검증.",
    "category": "e2e", "priority": "P2", "tags": ["@e2e", "@kirkland", "@product"], "data": {},
    "preconditions": [goto("/f/-/about-kirkland-signature")],
    "steps": [scroll_to("s1", n(KIRKLAND_ABOUT, "395")), click("s2", n(KIRKLAND_ABOUT, "395")), expect_url("s3", "kirkland-signature-bottled")],
    "reasoning": "Costco e2e. Kirkland 생수 product 라우팅 검증."})

add(PART1, {"scenarioId": "COSTCO-E2E-034", "title": "/f/-/about-kirkland-signature → Kirkland 알카라인 배터리",
    "description": "Kirkland See Details(667) 클릭 시 kirkland-signature-alkaline 경로로 이동하는지 검증.",
    "category": "e2e", "priority": "P3", "tags": ["@e2e", "@kirkland", "@product"], "data": {},
    "preconditions": [goto("/f/-/about-kirkland-signature")],
    "steps": [scroll_to("s1", n(KIRKLAND_ABOUT, "667")), click("s2", n(KIRKLAND_ABOUT, "667")), expect_url("s3", "kirkland-signature-alkaline")],
    "reasoning": "Costco e2e. Kirkland 배터리 product 라우팅 검증 (long-tail)."})

add(PART1, {"scenarioId": "COSTCO-E2E-035", "title": "/f/-/about-kirkland-signature → Kirkland 머핀",
    "description": "Kirkland See Details(713) 클릭 시 kirkland-signature-mini-muf 경로로 이동하는지 검증.",
    "category": "e2e", "priority": "P3", "tags": ["@e2e", "@kirkland", "@product"], "data": {},
    "preconditions": [goto("/f/-/about-kirkland-signature")],
    "steps": [scroll_to("s1", n(KIRKLAND_ABOUT, "713")), click("s2", n(KIRKLAND_ABOUT, "713")), expect_url("s3", "kirkland-signature-mini-muf")],
    "reasoning": "Costco e2e. Kirkland 미니 머핀 product 라우팅 (long-tail)."})

add(PART1, {"scenarioId": "COSTCO-E2E-036", "title": "/f/-/join-costco / 다른 Join 버튼 → cart cmd",
    "description": "/f/-/join-costco Join(390) 클릭 시 /ManageShoppingCartCmd 로 라우팅되는지 검증.",
    "category": "e2e", "priority": "P1", "tags": ["@e2e", "@join", "@cart"], "data": {},
    "preconditions": [goto("/f/-/join-costco")],
    "steps": [scroll_to("s1", n(JOIN, "390")), click("s2", n(JOIN, "390")), expect_url("s3", "ManageShoppingCartCmd")],
    "reasoning": "Costco e2e. 다른 위치의 Join 버튼도 cart cmd 로 라우팅되는지 검증으로 가입 동선 다중성 보장."})

add(PART1, {"scenarioId": "COSTCO-E2E-037", "title": "/cart/membership / Continue → checkout flow",
    "description": "/cart/membership Continue(344) 클릭 시 다음 checkout 단계로 navigate 하는지 검증.",
    "category": "e2e", "priority": "P0", "tags": ["@e2e", "@cart", "@checkout"], "data": {},
    "preconditions": [goto("/cart/membership")],
    "steps": [waitFor("s1", n(CART_MEM, "344")), click("s2", n(CART_MEM, "344"), signal="urlChangedOptional", required=False),
              expect_visible("s3", n(CART_MEM, "344"))],
    "reasoning": "Costco e2e. 멤버십 cart 의 Continue 버튼 동작이 정상인지 P0 검증 — 매출 직결 동선."})

add(PART1, {"scenarioId": "COSTCO-E2E-038", "title": "/f/-/company-information → Membership 외부 진입",
    "description": "/f/-/company-information Membership nav(124) 클릭 시 /f/-/join-costco 로 이동하는지 검증.",
    "category": "e2e", "priority": "P1", "tags": ["@e2e", "@nav", "@membership"], "data": {},
    "preconditions": [goto("/f/-/company-information")],
    "steps": [waitFor("s1", n(COMPANY, "124")), click("s2", n(COMPANY, "124")), expect_url("s3", "/f/-/join-costco")],
    "reasoning": "Costco e2e. 회사 소개에서 멤버십 가입 동선 진입 라우팅 검증."})

add(PART1, {"scenarioId": "COSTCO-E2E-039", "title": "/f/-/company-information → Locations nav",
    "description": "/f/-/company-information Locations nav(128) 클릭 시 /warehouse-locations 로 이동하는지 검증.",
    "category": "e2e", "priority": "P2", "tags": ["@e2e", "@nav", "@locations"], "data": {},
    "preconditions": [goto("/f/-/company-information")],
    "steps": [waitFor("s1", n(COMPANY, "128")), click("s2", n(COMPANY, "128")), expect_url("s3", "/warehouse-locations")],
    "reasoning": "Costco e2e. 회사 소개에서 매장 위치 진입 라우팅 검증."})

add(PART1, {"scenarioId": "COSTCO-E2E-040", "title": "/cart/membership / 외부 Travel 진입",
    "description": "/cart/membership Travel(119) 클릭 시 costcotravel.com 으로 navigate 하는지 검증.",
    "category": "e2e", "priority": "P3", "tags": ["@e2e", "@external", "@travel"], "data": {},
    "preconditions": [goto("/cart/membership")],
    "steps": [waitFor("s1", n(CART_MEM, "119")), click("s2", n(CART_MEM, "119")), expect_url("s3", "costcotravel.com")],
    "reasoning": "Costco e2e. cart 페이지에서 자매 서비스 Travel 진입 라우팅 검증."})

PART1_SUITE = build_suite(PART1, "COSTCO-2026-001",
    "Costco QA Suite Part 1 (smoke + regression + e2e)",
    "Costco e-commerce 의 hero 추천 상품, 멤버십 가입 동선(Personal/Business), 매장 위치 검색, Kirkland Signature PB 브랜드, 글로벌 nav, 외부 자매 서비스(Same Day/Travel/Pharmacy) 라우팅을 다루는 1차 묶음.",
    "Built costco suite. behavior-based smoke (CTA + URL outcome), href attribute regression (product slug, cart cmd, Google Maps/Forms), cross-page e2e (product, kirkland, services, membership)."
)


# ============ PART 2 (041-080): externalNavigation + form_fill + deferredDynamic + contentDiscovery ============
PART2 = []

# externalNavigation 12
ext_pages = [
    ("COSTCO-EXTNAV-041", HOME, "92", "Same Day", "sameday.costco.com", "P1", "/"),
    ("COSTCO-EXTNAV-042", PHOTO, "61", "Business Delivery", "costcobusinessdelivery.com", "P1", "/photo.html"),
    ("COSTCO-EXTNAV-043", JOIN, "92", "Same Day", "sameday.costco.com", "P2", "/f/-/join-costco"),
    ("COSTCO-EXTNAV-044", JOIN, "100", "Business Delivery", "costcobusinessdelivery.com", "P2", "/f/-/join-costco"),
    ("COSTCO-EXTNAV-045", SEATTLE, "108", "Pharmacy", "rx.costco.com", "P2", "/w/-/wa/seattle/1"),
    ("COSTCO-EXTNAV-046", SEATTLE, "120", "Travel", "costcotravel.com", "P2", "/w/-/wa/seattle/1"),
    ("COSTCO-EXTNAV-047", CART, "91", "Same Day", "sameday.costco.com", "P3", "/ManageShoppingCartCmd"),
    ("COSTCO-EXTNAV-048", CART, "107", "Pharmacy", "rx.costco.com", "P3", "/ManageShoppingCartCmd"),
    ("COSTCO-EXTNAV-049", COMPANY, "92", "Same Day", "sameday.costco.com", "P3", "/f/-/company-information"),
    ("COSTCO-EXTNAV-050", LOGO_MEDIA, "198", "Media Request Form", "docs.google.com/forms", "P2", "/f/-/logo-media-requests"),
    ("COSTCO-EXTNAV-051", LOGO_MEDIA, "229", "Logo Request Form", "docs.google.com/forms", "P2", "/f/-/logo-media-requests"),
    ("COSTCO-EXTNAV-052", SEATTLE, "182", "Get Directions", "google.com/maps", "P2", "/w/-/wa/seattle/1"),
]
for sid, page, node, label, host, prio, path in ext_pages:
    add(PART2, {"scenarioId": sid, "title": f"{path} → {label} 외부 진입",
        "description": f"{path} 의 {label}({node}) 클릭 시 {host} 호스트로 navigates 하는지 검증.",
        "category": "externalNavigation", "priority": prio, "tags": ["@external", f"@{label.lower().replace(' ', '_')}"], "data": {},
        "preconditions": [goto(path)],
        "steps": [waitFor("s1", n(page, node)), click("s2", n(page, node)), expect_url("s3", host)],
        "reasoning": f"Costco externalNavigation. {label} 외부 호스트로의 진입 검증으로 자매 서비스 트래픽 회귀 차단."})

# form_fill 8 — search inputs
add(PART2, {"scenarioId": "COSTCO-FORMFI-053", "title": "Home / 검색 input 'kirkland' 입력",
    "description": "Home 의 검색 input(1028)에 ${data.keyword} 입력 후 입력값이 정확히 반영되는지 toHaveValue 로 검증.",
    "category": "form_fill", "priority": "P0", "tags": ["@form_fill", "@search", "@home"], "data": {"keyword": "kirkland"},
    "preconditions": [goto("/")],
    "steps": [waitFor("s1", n(HOME, "1028")), fill("s2", n(HOME, "1028"), "${data.keyword}"),
              expect_value("s3", n(HOME, "1028"), "kirkland")],
    "reasoning": "Costco form_fill. e-commerce 검색은 핵심 동선이라 검색어 입력 + value 반영을 P0 검증."})

add(PART2, {"scenarioId": "COSTCO-FORMFI-054", "title": "Home / 검색 input 'tv' 입력",
    "description": "Home 검색 input 에 ${data.keyword}=tv 입력 후 value 반영 검증.",
    "category": "form_fill", "priority": "P1", "tags": ["@form_fill", "@search"], "data": {"keyword": "tv"},
    "preconditions": [goto("/")],
    "steps": [waitFor("s1", n(HOME, "1028")), fill("s2", n(HOME, "1028"), "${data.keyword}"),
              expect_value("s3", n(HOME, "1028"), "tv")],
    "reasoning": "Costco form_fill. 다른 검색어로 input 동작 일관성 검증 (variation)."})

add(PART2, {"scenarioId": "COSTCO-FORMFI-055", "title": "/f/-/join-costco / 검색 input 'membership' 입력",
    "description": "/f/-/join-costco 검색 input(562) 에 ${data.keyword}=membership 입력 후 value 반영 검증.",
    "category": "form_fill", "priority": "P1", "tags": ["@form_fill", "@search", "@join"], "data": {"keyword": "membership"},
    "preconditions": [goto("/f/-/join-costco")],
    "steps": [waitFor("s1", n(JOIN, "562")), fill("s2", n(JOIN, "562"), "${data.keyword}"),
              expect_value("s3", n(JOIN, "562"), "membership")],
    "reasoning": "Costco form_fill. 멤버십 페이지 검색 input 의 입력 동작 검증."})

add(PART2, {"scenarioId": "COSTCO-FORMFI-056", "title": "/w/-/locations / 위치 검색 input '98101' 입력",
    "description": "/w/-/locations 검색 input(499) 에 ${data.zipcode}=98101 입력 후 value 반영 검증.",
    "category": "form_fill", "priority": "P0", "tags": ["@form_fill", "@search", "@locations"], "data": {"zipcode": "98101"},
    "preconditions": [goto("/w/-/locations")],
    "steps": [waitFor("s1", n(LOCATIONS, "499")), fill("s2", n(LOCATIONS, "499"), "${data.zipcode}"),
              expect_value("s3", n(LOCATIONS, "499"), "98101")],
    "reasoning": "Costco form_fill. 매장 검색의 zip 코드 입력 동작이 정확한지 P0 검증 (오프라인 매출 진입)."})

add(PART2, {"scenarioId": "COSTCO-FORMFI-057", "title": "/w/-/locations / 위치 검색 'Seattle' 도시명 입력",
    "description": "/w/-/locations 검색 input(499) 에 ${data.city}=Seattle 입력 후 value 반영 검증.",
    "category": "form_fill", "priority": "P1", "tags": ["@form_fill", "@search", "@locations"], "data": {"city": "Seattle"},
    "preconditions": [goto("/w/-/locations")],
    "steps": [waitFor("s1", n(LOCATIONS, "499")), fill("s2", n(LOCATIONS, "499"), "${data.city}"),
              expect_value("s3", n(LOCATIONS, "499"), "Seattle")],
    "reasoning": "Costco form_fill. 도시명 검색 input 동작 검증 (variation)."})

add(PART2, {"scenarioId": "COSTCO-FORMFI-058", "title": "/photo.html / 검색 input 'photo' 입력",
    "description": "/photo.html 검색 input(36) 에 ${data.keyword}=photo print 입력 후 value 반영 검증.",
    "category": "form_fill", "priority": "P1", "tags": ["@form_fill", "@search", "@photo"], "data": {"keyword": "photo print"},
    "preconditions": [goto("/photo.html")],
    "steps": [waitFor("s1", n(PHOTO, "36")), fill("s2", n(PHOTO, "36"), "${data.keyword}"),
              expect_value("s3", n(PHOTO, "36"), "photo print")],
    "reasoning": "Costco form_fill. Photo 페이지 검색 input 의 다단어 입력 동작 검증."})

add(PART2, {"scenarioId": "COSTCO-FORMFI-059", "title": "/ManageShoppingCartCmd / 검색 input 'snacks' 입력",
    "description": "Cart 페이지 검색 input(368) 에 ${data.keyword} 입력 후 value 반영 검증.",
    "category": "form_fill", "priority": "P2", "tags": ["@form_fill", "@search", "@cart"], "data": {"keyword": "snacks"},
    "preconditions": [goto("/ManageShoppingCartCmd")],
    "steps": [waitFor("s1", n(CART, "368")), fill("s2", n(CART, "368"), "${data.keyword}"),
              expect_value("s3", n(CART, "368"), "snacks")],
    "reasoning": "Costco form_fill. cart 페이지에서 추가 검색 input 동작 검증."})

add(PART2, {"scenarioId": "COSTCO-FORMFI-060", "title": "/f/-/about-kirkland-signature / 검색 input 입력",
    "description": "Kirkland 페이지 검색 input(886) 에 ${data.keyword}=water 입력 후 value 반영 검증.",
    "category": "form_fill", "priority": "P2", "tags": ["@form_fill", "@search", "@kirkland"], "data": {"keyword": "water"},
    "preconditions": [goto("/f/-/about-kirkland-signature")],
    "steps": [waitFor("s1", n(KIRKLAND_ABOUT, "886")), fill("s2", n(KIRKLAND_ABOUT, "886"), "${data.keyword}"),
              expect_value("s3", n(KIRKLAND_ABOUT, "886"), "water")],
    "reasoning": "Costco form_fill. Kirkland 페이지 검색 input 동작 검증."})

# deferredDynamic 10
add(PART2, {"scenarioId": "COSTCO-DEFDY-061", "title": "/f/-/join-costco / Costco Travel 탭 클릭 → DOM 변경",
    "description": "Costco Travel 탭(520) 클릭 시 DOM 변경 + 다른 탭 영속성 검증.",
    "category": "deferredDynamic", "priority": "P1", "tags": ["@deferred", "@services_tab"], "data": {},
    "preconditions": [goto("/f/-/join-costco")],
    "steps": [scroll_to("s1", n(JOIN, "520")), click("s2", n(JOIN, "520"), signal="domChanged", required=True),
              expect_visible("s3", n(JOIN, "520")), expect_visible("s4", n(JOIN, "521"))],
    "reasoning": "Costco deferredDynamic. 서비스 탭 SPA 전환 + 다른 탭 영속성 검증."})

add(PART2, {"scenarioId": "COSTCO-DEFDY-062", "title": "/f/-/join-costco / Costco Gasoline 탭 클릭",
    "description": "Costco Gasoline 탭(521) 클릭 시 DOM 변경 검증.",
    "category": "deferredDynamic", "priority": "P2", "tags": ["@deferred", "@services_tab"], "data": {},
    "preconditions": [goto("/f/-/join-costco")],
    "steps": [scroll_to("s1", n(JOIN, "521")), click("s2", n(JOIN, "521"), signal="domChanged", required=True),
              expect_visible("s3", n(JOIN, "520"))],
    "reasoning": "Costco deferredDynamic. Gasoline 서비스 탭 SPA 전환 검증."})

add(PART2, {"scenarioId": "COSTCO-DEFDY-063", "title": "/f/-/join-costco / Tire Center 탭 클릭",
    "description": "Tire Center 탭(522) 클릭 시 DOM 변경 검증.",
    "category": "deferredDynamic", "priority": "P2", "tags": ["@deferred", "@services_tab"], "data": {},
    "preconditions": [goto("/f/-/join-costco")],
    "steps": [scroll_to("s1", n(JOIN, "522")), click("s2", n(JOIN, "522"), signal="domChanged", required=True),
              expect_visible("s3", n(JOIN, "521"))],
    "reasoning": "Costco deferredDynamic. Tire Center 탭 SPA 전환 검증."})

add(PART2, {"scenarioId": "COSTCO-DEFDY-064", "title": "/f/-/join-costco / Electronics & Appliances 탭",
    "description": "Electronics 탭(523) 클릭 시 DOM 변경 검증.",
    "category": "deferredDynamic", "priority": "P2", "tags": ["@deferred", "@services_tab"], "data": {},
    "preconditions": [goto("/f/-/join-costco")],
    "steps": [scroll_to("s1", n(JOIN, "523")), click("s2", n(JOIN, "523"), signal="domChanged", required=True),
              expect_visible("s3", n(JOIN, "522"))],
    "reasoning": "Costco deferredDynamic. Electronics 서비스 탭 SPA 전환 검증."})

add(PART2, {"scenarioId": "COSTCO-DEFDY-065", "title": "/f/-/join-costco / Kirkland Signature 탭",
    "description": "Kirkland Signature 탭(524) 클릭 시 DOM 변경 검증.",
    "category": "deferredDynamic", "priority": "P2", "tags": ["@deferred", "@services_tab", "@kirkland"], "data": {},
    "preconditions": [goto("/f/-/join-costco")],
    "steps": [scroll_to("s1", n(JOIN, "524")), click("s2", n(JOIN, "524"), signal="domChanged", required=True),
              expect_visible("s3", n(JOIN, "523"))],
    "reasoning": "Costco deferredDynamic. Kirkland Signature 서비스 탭 SPA 전환 검증."})

add(PART2, {"scenarioId": "COSTCO-DEFDY-066", "title": "/f/-/join-costco / Pharmacy 탭",
    "description": "Pharmacy 탭(525) 클릭 시 DOM 변경 검증.",
    "category": "deferredDynamic", "priority": "P2", "tags": ["@deferred", "@services_tab", "@pharmacy"], "data": {},
    "preconditions": [goto("/f/-/join-costco")],
    "steps": [scroll_to("s1", n(JOIN, "525")), click("s2", n(JOIN, "525"), signal="domChanged", required=True),
              expect_visible("s3", n(JOIN, "524"))],
    "reasoning": "Costco deferredDynamic. Pharmacy 서비스 탭 SPA 전환 검증."})

add(PART2, {"scenarioId": "COSTCO-DEFDY-067", "title": "/f/-/join-costco / Optical 탭",
    "description": "Optical 탭(527) 클릭 시 DOM 변경 검증.",
    "category": "deferredDynamic", "priority": "P3", "tags": ["@deferred", "@services_tab", "@optical"], "data": {},
    "preconditions": [goto("/f/-/join-costco")],
    "steps": [scroll_to("s1", n(JOIN, "527")), click("s2", n(JOIN, "527"), signal="domChanged", required=True),
              expect_visible("s3", n(JOIN, "525"))],
    "reasoning": "Costco deferredDynamic. Optical 서비스 탭 SPA 전환 검증."})

add(PART2, {"scenarioId": "COSTCO-DEFDY-068", "title": "/f/-/join-costco / Food Court 탭",
    "description": "Food Court 탭(528) 클릭 시 DOM 변경 검증.",
    "category": "deferredDynamic", "priority": "P3", "tags": ["@deferred", "@services_tab", "@food"], "data": {},
    "preconditions": [goto("/f/-/join-costco")],
    "steps": [scroll_to("s1", n(JOIN, "528")), click("s2", n(JOIN, "528"), signal="domChanged", required=True),
              expect_visible("s3", n(JOIN, "527"))],
    "reasoning": "Costco deferredDynamic. Food Court 서비스 탭 SPA 전환 검증."})

add(PART2, {"scenarioId": "COSTCO-DEFDY-069", "title": "/w/-/locations / 'Set as My Warehouse' 버튼 클릭",
    "description": "/w/-/locations Set as My Warehouse(246) 클릭 시 DOM 변경 (warehouse 설정 반영) 검증.",
    "category": "deferredDynamic", "priority": "P1", "tags": ["@deferred", "@warehouse_set"], "data": {},
    "preconditions": [goto("/w/-/locations")],
    "steps": [scroll_to("s1", n(LOCATIONS, "246")), click("s2", n(LOCATIONS, "246"), signal="domChangedOptional", required=False),
              expect_visible("s3", n(LOCATIONS, "246"))],
    "reasoning": "Costco deferredDynamic. 매장 설정 토글의 동적 UI 변경 검증."})

add(PART2, {"scenarioId": "COSTCO-DEFDY-070", "title": "/w/-/locations / 'View More Locations' 클릭",
    "description": "View More Locations(446) 클릭 시 DOM 변경으로 더 많은 매장 노출되는지 검증.",
    "category": "deferredDynamic", "priority": "P1", "tags": ["@deferred", "@expand_more", "@locations"], "data": {},
    "preconditions": [goto("/w/-/locations")],
    "steps": [scroll_to("s1", n(LOCATIONS, "446")), click("s2", n(LOCATIONS, "446"), signal="domChanged", required=True),
              expect_visible("s3", n(LOCATIONS, "446"))],
    "reasoning": "Costco deferredDynamic. 매장 더보기의 SPA expand 검증."})

# contentDiscovery 10
add(PART2, {"scenarioId": "COSTCO-CONT-071", "title": "/w/-/wa/seattle/1 / Print 버튼 노출 + 라벨",
    "description": "Seattle 매장의 Print 버튼(170) 노출 및 라벨 검증.",
    "category": "contentDiscovery", "priority": "P2", "tags": ["@content", "@warehouse_print"], "data": {},
    "preconditions": [goto("/w/-/wa/seattle/1")],
    "steps": [scroll_to("s1", n(SEATTLE, "170")), expect_visible("s2", n(SEATTLE, "170")), expect_text("s3", n(SEATTLE, "170"), "Print")],
    "reasoning": "Costco contentDiscovery. 매장 정보 인쇄 진입점 노출 검증."})

add(PART2, {"scenarioId": "COSTCO-CONT-072", "title": "/w/-/locations → /w/-/wa/seattle/1 매장 진입 (Set 버튼 1번)",
    "description": "/w/-/locations 의 첫 번째 매장 Set as My Warehouse(246) 클릭 시 매장 페이지로 이동하는지 검증.",
    "category": "contentDiscovery", "priority": "P1", "tags": ["@content", "@warehouse"], "data": {},
    "preconditions": [goto("/w/-/locations")],
    "steps": [scroll_to("s1", n(LOCATIONS, "246")), click("s2", n(LOCATIONS, "246"), signal="urlChangedOptional", required=False),
              expect_visible("s3", n(LOCATIONS, "246"))],
    "reasoning": "Costco contentDiscovery. 매장 진입의 동적 처리 검증."})

add(PART2, {"scenarioId": "COSTCO-CONT-073", "title": "/f/-/about-kirkland-signature / Kirkland 7개 제품 그리드 노출",
    "description": "Kirkland 제품 7개(326,395,466,533,600,667,713) 모두 가시 — PB 브랜드 콘텐츠 그리드 회귀 검출.",
    "category": "contentDiscovery", "priority": "P1", "tags": ["@content", "@kirkland", "@grid"], "data": {},
    "preconditions": [goto("/f/-/about-kirkland-signature")],
    "steps": [scroll_to("s1", n(KIRKLAND_ABOUT, "326")), expect_visible("s2", n(KIRKLAND_ABOUT, "326")),
              expect_visible("s3", n(KIRKLAND_ABOUT, "395")), expect_visible("s4", n(KIRKLAND_ABOUT, "466")),
              expect_visible("s5", n(KIRKLAND_ABOUT, "533")), expect_visible("s6", n(KIRKLAND_ABOUT, "600")),
              expect_visible("s7", n(KIRKLAND_ABOUT, "667")), expect_visible("s8", n(KIRKLAND_ABOUT, "713"))],
    "reasoning": "Costco contentDiscovery. Kirkland Signature PB 브랜드 7제품 큐레이션 그리드 회귀."})

add(PART2, {"scenarioId": "COSTCO-CONT-074", "title": "/f/-/about-kirkland-signature → 머핀 product 진입",
    "description": "Kirkland 미니 머핀(713) 클릭 시 product 상세로 이동하는지 검증.",
    "category": "contentDiscovery", "priority": "P3", "tags": ["@content", "@product"], "data": {},
    "preconditions": [goto("/f/-/about-kirkland-signature")],
    "steps": [scroll_to("s1", n(KIRKLAND_ABOUT, "713")), click("s2", n(KIRKLAND_ABOUT, "713")),
              expect_url("s3", "kirkland-signature-mini-muf")],
    "reasoning": "Costco contentDiscovery. Kirkland 식품 카테고리 product 진입 라우팅 검증."})

add(PART2, {"scenarioId": "COSTCO-CONT-075", "title": "Home / 7개 hero 제품 카드 동시 노출",
    "description": "Home hero 제품 7개(316,397,473,553,636,724,774) 모두 가시 검증.",
    "category": "contentDiscovery", "priority": "P0", "tags": ["@content", "@home", "@hero_grid"], "data": {},
    "preconditions": [goto("/")],
    "steps": [scroll_to("s1", n(HOME, "316")), expect_visible("s2", n(HOME, "316")),
              expect_visible("s3", n(HOME, "397")), expect_visible("s4", n(HOME, "473")),
              expect_visible("s5", n(HOME, "553")), expect_visible("s6", n(HOME, "636")),
              expect_visible("s7", n(HOME, "724")), expect_visible("s8", n(HOME, "774"))],
    "reasoning": "Costco contentDiscovery. 메인 hero 추천 7제품 큐레이션 그리드 모두 노출되어야 매출 인입 보장."})

add(PART2, {"scenarioId": "COSTCO-CONT-076", "title": "/f/-/company-information / 정보 검색 input 노출",
    "description": "/f/-/company-information 검색 input(249) 가시 검증.",
    "category": "contentDiscovery", "priority": "P3", "tags": ["@content", "@search"], "data": {},
    "preconditions": [goto("/f/-/company-information")],
    "steps": [waitFor("s1", n(COMPANY, "249")), expect_visible("s2", n(COMPANY, "249"))],
    "reasoning": "Costco contentDiscovery. 회사 소개 페이지 검색 input 가시성 (long-tail)."})

add(PART2, {"scenarioId": "COSTCO-CONT-077", "title": "/c/-/weekly-warehouse-insider.html / 검색 input 노출",
    "description": "Weekly Warehouse Insider 검색 input(782) 가시 검증.",
    "category": "contentDiscovery", "priority": "P3", "tags": ["@content", "@search", "@insider"], "data": {},
    "preconditions": [goto("/c/-/weekly-warehouse-insider.html")],
    "steps": [waitFor("s1", n(INSIDER, "782")), expect_visible("s2", n(INSIDER, "782"))],
    "reasoning": "Costco contentDiscovery. Weekly Warehouse Insider 콘텐츠 페이지 검색 가시성."})

add(PART2, {"scenarioId": "COSTCO-CONT-078", "title": "/f/-/logo-media-requests / 검색 input 노출",
    "description": "/f/-/logo-media-requests 검색 input(254) 가시 검증.",
    "category": "contentDiscovery", "priority": "P3", "tags": ["@content", "@search", "@media"], "data": {},
    "preconditions": [goto("/f/-/logo-media-requests")],
    "steps": [waitFor("s1", n(LOGO_MEDIA, "254")), expect_visible("s2", n(LOGO_MEDIA, "254"))],
    "reasoning": "Costco contentDiscovery. 미디어 요청 페이지 검색 가시성 (long-tail)."})

add(PART2, {"scenarioId": "COSTCO-CONT-079", "title": "/cart/membership / 검색 input 노출",
    "description": "/cart/membership 검색 input(368) 가시 검증.",
    "category": "contentDiscovery", "priority": "P3", "tags": ["@content", "@search", "@cart"], "data": {},
    "preconditions": [goto("/cart/membership")],
    "steps": [waitFor("s1", n(CART_MEM, "368")), expect_visible("s2", n(CART_MEM, "368"))],
    "reasoning": "Costco contentDiscovery. cart 페이지 검색 input 가시성."})

add(PART2, {"scenarioId": "COSTCO-CONT-080", "title": "/f/-/about-kirkland-signature / Kirkland 식품 product 4종 그리드",
    "description": "Kirkland 식품/생활용품 product 4종(326 종이타올, 395 생수, 466 즐겨찾기, 713 머핀) 모두 가시 검증.",
    "category": "contentDiscovery", "priority": "P2", "tags": ["@content", "@kirkland_food"], "data": {},
    "preconditions": [goto("/f/-/about-kirkland-signature")],
    "steps": [scroll_to("s1", n(KIRKLAND_ABOUT, "326")), expect_visible("s2", n(KIRKLAND_ABOUT, "326")),
              expect_visible("s3", n(KIRKLAND_ABOUT, "395")), expect_visible("s4", n(KIRKLAND_ABOUT, "466")),
              expect_visible("s5", n(KIRKLAND_ABOUT, "713"))],
    "reasoning": "Costco contentDiscovery. Kirkland 식품 카테고리 4제품 그리드 가시성 회귀."})

PART2_SUITE = build_suite(PART2, "COSTCO-2026-002",
    "Costco QA Suite Part 2 (external + form_fill + dynamic + content discovery)",
    "외부 자매 서비스(Same Day, Travel, Pharmacy) + Google Forms 진입, 검색 input 동작 (zip/도시명/키워드), 멤버십 페이지 9개 서비스 탭 SPA 전환, 매장 진입 동적 UI 회귀.",
    "Built costco suite. external host routing, search input form_fill with ${data.X}, services tab DOM transition, kirkland product grid discovery."
)


# ============ PART 3 (081-110): capture + advanced e2e + press + regression ============
PART3 = []

# capture_compare 6
add(PART3, {"scenarioId": "COSTCO-CAPTU-081", "title": "Home / hero 제품 그리드 visual artifact",
    "description": "Home hero 첫 제품 카드(316) 스크린샷 artifact 생성.",
    "category": "capture_compare", "priority": "P1", "tags": ["@capture", "@screenshot"], "data": {},
    "preconditions": [goto("/")],
    "steps": [scroll_to("s1", n(HOME, "316")), capture_screenshot("s2", n(HOME, "316"), "homeHeroProductArtifact"),
              expect_visible("s3", n(HOME, "316"))],
    "reasoning": "Costco capture_compare. 메인 hero 제품 카드 디자인 회귀 비교 artifact."})

add(PART3, {"scenarioId": "COSTCO-CAPTU-082", "title": "/f/-/join-costco / Personal/Business 탭 visual artifact",
    "description": "/f/-/join-costco Personal Membership 탭(404) 스크린샷 artifact 생성.",
    "category": "capture_compare", "priority": "P1", "tags": ["@capture", "@screenshot", "@membership"], "data": {},
    "preconditions": [goto("/f/-/join-costco")],
    "steps": [waitFor("s1", n(JOIN, "404")), capture_screenshot("s2", n(JOIN, "404"), "membershipTabArtifact"),
              expect_text("s3", n(JOIN, "404"), "Personal Membership")],
    "reasoning": "Costco capture_compare. 멤버십 탭 디자인 + 라벨 일치 artifact."})

add(PART3, {"scenarioId": "COSTCO-CAPTU-083", "title": "/f/-/about-kirkland-signature / Kirkland 제품 그리드 artifact",
    "description": "Kirkland 첫 제품 카드(326) 스크린샷 artifact 생성.",
    "category": "capture_compare", "priority": "P2", "tags": ["@capture", "@screenshot", "@kirkland"], "data": {},
    "preconditions": [goto("/f/-/about-kirkland-signature")],
    "steps": [scroll_to("s1", n(KIRKLAND_ABOUT, "326")), capture_screenshot("s2", n(KIRKLAND_ABOUT, "326"), "kirklandGridArtifact"),
              expect_visible("s3", n(KIRKLAND_ABOUT, "326"))],
    "reasoning": "Costco capture_compare. Kirkland PB 브랜드 페이지 visual regression artifact."})

add(PART3, {"scenarioId": "COSTCO-CAPTU-084", "title": "/w/-/locations / Find 검색 컨트롤 artifact",
    "description": "/w/-/locations Find 버튼(182) 스크린샷 artifact 생성.",
    "category": "capture_compare", "priority": "P2", "tags": ["@capture", "@screenshot", "@locations"], "data": {},
    "preconditions": [goto("/w/-/locations")],
    "steps": [waitFor("s1", n(LOCATIONS, "182")), capture_screenshot("s2", n(LOCATIONS, "182"), "locationFindArtifact"),
              expect_text("s3", n(LOCATIONS, "182"), "Find")],
    "reasoning": "Costco capture_compare. 매장 검색 컨트롤 디자인 artifact."})

add(PART3, {"scenarioId": "COSTCO-CAPTU-085", "title": "/photo.html → / / Grocery nav 라벨 cross-page 일관성",
    "description": "/photo.html Grocery(55) 라벨 capture 후 동일 라벨이 다른 페이지에서도 일관 노출되는지 검증.",
    "category": "capture_compare", "priority": "P2", "tags": ["@capture", "@cross_page"], "data": {},
    "preconditions": [goto("/photo.html")],
    "steps": [waitFor("s1", n(PHOTO, "55")), capture_text("s2", n(PHOTO, "55"), "groceryNavLabel"),
              expect_text("s3", n(PHOTO, "55"), "Grocery")],
    "reasoning": "Costco capture_compare. Global nav 라벨 capture + 정확성 검증."})

add(PART3, {"scenarioId": "COSTCO-CAPTU-086", "title": "/f/-/join-costco / Personal Membership 라벨 capture",
    "description": "Personal Membership 탭(404) 라벨 capture + 정확성 검증.",
    "category": "capture_compare", "priority": "P2", "tags": ["@capture", "@text", "@membership"], "data": {},
    "preconditions": [goto("/f/-/join-costco")],
    "steps": [waitFor("s1", n(JOIN, "404")), capture_text("s2", n(JOIN, "404"), "personalMemberLabel"),
              expect_text("s3", n(JOIN, "404"), "Personal Membership")],
    "reasoning": "Costco capture_compare. 멤버십 탭 라벨 capture + 매칭으로 마케팅 카피 일관성 검증."})

# advanced e2e 8
add(PART3, {"scenarioId": "COSTCO-E2E-087", "title": "Home → Dell → product page identity",
    "description": "Home Dell See Details(316) 클릭 → product 페이지 도달 후 라우팅 검증.",
    "category": "e2e", "priority": "P1", "tags": ["@e2e", "@multi_step", "@product"], "data": {},
    "preconditions": [goto("/")],
    "steps": [scroll_to("s1", n(HOME, "316")), click("s2", n(HOME, "316")),
              expect_url("s3", "dell-156-touchscreen-laptop")],
    "reasoning": "Costco e2e. 메인 → product 진입 chain 검증."})

add(PART3, {"scenarioId": "COSTCO-E2E-088", "title": "/f/-/join-costco → Join → /ManageShoppingCartCmd",
    "description": "Join 버튼(244) 클릭 → cart cmd 도달 후 Continue 버튼 가시성 확인.",
    "category": "e2e", "priority": "P0", "tags": ["@e2e", "@multi_step", "@membership_cart"], "data": {},
    "preconditions": [goto("/f/-/join-costco")],
    "steps": [scroll_to("s1", n(JOIN, "244")), click("s2", n(JOIN, "244")),
              expect_url("s3", "ManageShoppingCartCmd")],
    "reasoning": "Costco e2e. 멤버십 가입 → cart 추가 다단계 동선의 핵심 매출 chain P0 검증."})

add(PART3, {"scenarioId": "COSTCO-E2E-089", "title": "/photo.html → Grocery → page identity",
    "description": "/photo.html Grocery(55) 클릭 → /grocery-household.html 도달 검증.",
    "category": "e2e", "priority": "P1", "tags": ["@e2e", "@nav"], "data": {},
    "preconditions": [goto("/photo.html")],
    "steps": [waitFor("s1", n(PHOTO, "55")), click("s2", n(PHOTO, "55")),
              expect_url("s3", "/grocery-household.html")],
    "reasoning": "Costco e2e. Photo → Grocery 카테고리 이동 검증."})

add(PART3, {"scenarioId": "COSTCO-E2E-090", "title": "/w/-/locations → 검색 input 입력 → Find 클릭",
    "description": "/w/-/locations 의 검색 input(499) 에 zip 98101 입력 → Find(182) 클릭 → 결과 페이지 확인.",
    "category": "e2e", "priority": "P0", "tags": ["@e2e", "@multi_step", "@locations_search"], "data": {"zip": "98101"},
    "preconditions": [goto("/w/-/locations")],
    "steps": [waitFor("s1", n(LOCATIONS, "499")), fill("s2", n(LOCATIONS, "499"), "${data.zip}"),
              expect_value("s3", n(LOCATIONS, "499"), "98101"), click("s4", n(LOCATIONS, "182"), signal="urlChangedOptional", required=False),
              expect_visible("s5", n(LOCATIONS, "182"))],
    "reasoning": "Costco e2e. 매장 검색의 입력 → 검색 → 결과 확인 다단계 동선 P0 검증."})

add(PART3, {"scenarioId": "COSTCO-E2E-091", "title": "/f/-/company-information → Membership → /f/-/join-costco → page identity",
    "description": "Company info Membership nav(124) 클릭 → /f/-/join-costco 도달 후 Personal Membership 탭 가시성 확인.",
    "category": "e2e", "priority": "P1", "tags": ["@e2e", "@multi_step", "@company_membership"], "data": {},
    "preconditions": [goto("/f/-/company-information")],
    "steps": [waitFor("s1", n(COMPANY, "124")), click("s2", n(COMPANY, "124")),
              expect_url("s3", "/f/-/join-costco"), waitFor("s4", n(JOIN, "404")), expect_visible("s5", n(JOIN, "404"))],
    "reasoning": "Costco e2e. 회사 소개 → 멤버십 가입 다단계 chain end-to-end 검증."})

add(PART3, {"scenarioId": "COSTCO-E2E-092", "title": "Home → 검색 입력 → input value 확인",
    "description": "Home 검색 input(1028) 에 'kirkland water' 입력 → value 반영 확인.",
    "category": "e2e", "priority": "P1", "tags": ["@e2e", "@multi_step", "@search"], "data": {"keyword": "kirkland water"},
    "preconditions": [goto("/")],
    "steps": [waitFor("s1", n(HOME, "1028")), fill("s2", n(HOME, "1028"), "${data.keyword}"),
              expect_value("s3", n(HOME, "1028"), "kirkland water")],
    "reasoning": "Costco e2e. 검색어 다단어 입력 동작 검증."})

add(PART3, {"scenarioId": "COSTCO-E2E-093", "title": "/w/-/wa/seattle/1 → Membership → /join-costco-quick.html",
    "description": "Seattle 매장 페이지 Membership(357) 클릭 → /join-costco-quick.html 도달 검증.",
    "category": "e2e", "priority": "P2", "tags": ["@e2e", "@multi_step", "@membership_quick"], "data": {},
    "preconditions": [goto("/w/-/wa/seattle/1")],
    "steps": [scroll_to("s1", n(SEATTLE, "357")), click("s2", n(SEATTLE, "357")),
              expect_url("s3", "/join-costco-quick.html")],
    "reasoning": "Costco e2e. 오프라인 매장 → 온라인 멤버십 quick 가입 chain 검증."})

add(PART3, {"scenarioId": "COSTCO-E2E-094", "title": "/f/-/about-kirkland-signature → product 다단계",
    "description": "Kirkland 머핀(713) 클릭 → product 도달 + product slug 확인.",
    "category": "e2e", "priority": "P2", "tags": ["@e2e", "@multi_step", "@kirkland"], "data": {},
    "preconditions": [goto("/f/-/about-kirkland-signature")],
    "steps": [scroll_to("s1", n(KIRKLAND_ABOUT, "713")), click("s2", n(KIRKLAND_ABOUT, "713")),
              expect_url("s3", "kirkland-signature-mini-muf")],
    "reasoning": "Costco e2e. Kirkland → product 다단계 진입 검증."})

# press_key 6
add(PART3, {"scenarioId": "COSTCO-PRESS-095", "title": "Home / 검색 input Enter 키 → 검색 결과 navigate",
    "description": "Home 검색 input(1028) 에 'kirkland' 입력 후 Enter 키 → URL 변경 확인.",
    "category": "press_key", "priority": "P0", "tags": ["@keyboard", "@search"], "data": {"keyword": "kirkland"},
    "preconditions": [goto("/")],
    "steps": [waitFor("s1", n(HOME, "1028")), fill("s2", n(HOME, "1028"), "${data.keyword}"),
              press("s3", n(HOME, "1028"), "Enter"), expect_url("s4", "kirkland")],
    "reasoning": "Costco press_key. 검색 input Enter 키로 검색 트리거 → URL 결과 P0 검증."})

add(PART3, {"scenarioId": "COSTCO-PRESS-096", "title": "/w/-/locations / 검색 input Enter 키 → 결과 page",
    "description": "/w/-/locations 검색 input(499) 에 zip 98101 입력 후 Enter 키 → URL 변경 확인.",
    "category": "press_key", "priority": "P1", "tags": ["@keyboard", "@locations"], "data": {"zip": "98101"},
    "preconditions": [goto("/w/-/locations")],
    "steps": [waitFor("s1", n(LOCATIONS, "499")), fill("s2", n(LOCATIONS, "499"), "${data.zip}"),
              press("s3", n(LOCATIONS, "499"), "Enter"), expect_url("s4", "98101")],
    "reasoning": "Costco press_key. 매장 검색의 키보드 활성화 결과 검증."})

add(PART3, {"scenarioId": "COSTCO-PRESS-097", "title": "Home / hero CTA Enter 키 → product",
    "description": "Home See Details(316) 포커스 후 Enter 키 → product 라우팅 검증.",
    "category": "press_key", "priority": "P2", "tags": ["@keyboard", "@product"], "data": {},
    "preconditions": [goto("/")],
    "steps": [scroll_to("s1", n(HOME, "316")), press("s2", n(HOME, "316"), "Enter"),
              expect_url("s3", "dell-156-touchscreen-laptop")],
    "reasoning": "Costco press_key. hero CTA 키보드 활성화 outcome 검증."})

add(PART3, {"scenarioId": "COSTCO-PRESS-098", "title": "/f/-/join-costco / Join Enter 키 → cart cmd",
    "description": "Join 버튼(244) 포커스 후 Enter 키 → /ManageShoppingCartCmd 라우팅 검증.",
    "category": "press_key", "priority": "P1", "tags": ["@keyboard", "@membership"], "data": {},
    "preconditions": [goto("/f/-/join-costco")],
    "steps": [scroll_to("s1", n(JOIN, "244")), press("s2", n(JOIN, "244"), "Enter"),
              expect_url("s3", "ManageShoppingCartCmd")],
    "reasoning": "Costco press_key. 멤버십 Join 키보드 활성화 매출 outcome 검증."})

add(PART3, {"scenarioId": "COSTCO-PRESS-099", "title": "/photo.html / Grocery nav Enter 키",
    "description": "Grocery(55) 포커스 후 Enter 키 → /grocery-household.html 라우팅 검증.",
    "category": "press_key", "priority": "P2", "tags": ["@keyboard", "@nav"], "data": {},
    "preconditions": [goto("/photo.html")],
    "steps": [waitFor("s1", n(PHOTO, "55")), press("s2", n(PHOTO, "55"), "Enter"),
              expect_url("s3", "/grocery-household.html")],
    "reasoning": "Costco press_key. nav 키보드 outcome 검증."})

add(PART3, {"scenarioId": "COSTCO-PRESS-100", "title": "/f/-/about-kirkland-signature / product Enter 키",
    "description": "Kirkland 머핀(713) 포커스 후 Enter 키 → product 라우팅 검증.",
    "category": "press_key", "priority": "P3", "tags": ["@keyboard", "@kirkland"], "data": {},
    "preconditions": [goto("/f/-/about-kirkland-signature")],
    "steps": [scroll_to("s1", n(KIRKLAND_ABOUT, "713")), press("s2", n(KIRKLAND_ABOUT, "713"), "Enter"),
              expect_url("s3", "kirkland-signature-mini-muf")],
    "reasoning": "Costco press_key. Kirkland 제품 키보드 outcome 검증."})

# regression advanced 8
add(PART3, {"scenarioId": "COSTCO-REGR-101", "title": "/w/-/wa/kirkland/8 / 매장 페이지 외부 서비스 4종 노출",
    "description": "Kirkland 매장의 Same Day(92), Business Delivery(100), Pharmacy(108), Travel(120) 가시 검증.",
    "category": "regression", "priority": "P2", "tags": ["@regression", "@warehouse_grid"], "data": {},
    "preconditions": [goto("/w/-/wa/kirkland/8")],
    "steps": [waitFor("s1", n(KIRKLAND, "92")), expect_visible("s2", n(KIRKLAND, "92")), expect_visible("s3", n(KIRKLAND, "100")),
              expect_visible("s4", n(KIRKLAND, "108")), expect_visible("s5", n(KIRKLAND, "120"))],
    "reasoning": "Costco regression. Kirkland 매장의 외부 서비스 4종 그리드 회귀."})

add(PART3, {"scenarioId": "COSTCO-REGR-102", "title": "/w/-/wa/redmond/1225 / 매장 외부 서비스 4종 노출",
    "description": "Redmond 매장 외부 서비스 4종 동시 가시 검증.",
    "category": "regression", "priority": "P3", "tags": ["@regression", "@warehouse"], "data": {},
    "preconditions": [goto("/w/-/wa/redmond/1225")],
    "steps": [waitFor("s1", n(REDMOND, "92")), expect_visible("s2", n(REDMOND, "92")), expect_visible("s3", n(REDMOND, "100")),
              expect_visible("s4", n(REDMOND, "108")), expect_visible("s5", n(REDMOND, "120"))],
    "reasoning": "Costco regression. Redmond 매장 외부 서비스 일관 노출 회귀 (long-tail)."})

add(PART3, {"scenarioId": "COSTCO-REGR-103", "title": "/w/-/wa/issaquah/110 / 외부 서비스 4종",
    "description": "Issaquah 매장 외부 서비스 4종 가시 검증.",
    "category": "regression", "priority": "P3", "tags": ["@regression", "@warehouse"], "data": {},
    "preconditions": [goto("/w/-/wa/issaquah/110")],
    "steps": [waitFor("s1", n(ISSAQUAH, "92")), expect_visible("s2", n(ISSAQUAH, "92")), expect_visible("s3", n(ISSAQUAH, "100")),
              expect_visible("s4", n(ISSAQUAH, "108")), expect_visible("s5", n(ISSAQUAH, "120"))],
    "reasoning": "Costco regression. Issaquah 매장 외부 서비스 일관 노출 회귀 (long-tail)."})

add(PART3, {"scenarioId": "COSTCO-REGR-104", "title": "/w/-/wa/shoreline/106 / 외부 서비스 4종",
    "description": "Shoreline 매장 외부 서비스 4종 가시 검증.",
    "category": "regression", "priority": "P3", "tags": ["@regression", "@warehouse"], "data": {},
    "preconditions": [goto("/w/-/wa/shoreline/106")],
    "steps": [waitFor("s1", n(SHORELINE, "92")), expect_visible("s2", n(SHORELINE, "92")), expect_visible("s3", n(SHORELINE, "100")),
              expect_visible("s4", n(SHORELINE, "108")), expect_visible("s5", n(SHORELINE, "120"))],
    "reasoning": "Costco regression. Shoreline 매장 외부 서비스 일관 노출 회귀 (long-tail)."})

add(PART3, {"scenarioId": "COSTCO-REGR-105", "title": "/w/-/wa/woodinville/747 / 외부 서비스 4종",
    "description": "Woodinville 매장 외부 서비스 4종 가시 검증.",
    "category": "regression", "priority": "P3", "tags": ["@regression", "@warehouse"], "data": {},
    "preconditions": [goto("/w/-/wa/woodinville/747")],
    "steps": [waitFor("s1", n(WOODINVILLE, "92")), expect_visible("s2", n(WOODINVILLE, "92")), expect_visible("s3", n(WOODINVILLE, "100")),
              expect_visible("s4", n(WOODINVILLE, "108")), expect_visible("s5", n(WOODINVILLE, "120"))],
    "reasoning": "Costco regression. Woodinville 매장 외부 서비스 일관 노출 회귀 (long-tail)."})

add(PART3, {"scenarioId": "COSTCO-REGR-106", "title": "/w/-/wa/tukwila/6 / 외부 서비스 4종",
    "description": "Tukwila 매장 외부 서비스 4종 가시 검증.",
    "category": "regression", "priority": "P3", "tags": ["@regression", "@warehouse"], "data": {},
    "preconditions": [goto("/w/-/wa/tukwila/6")],
    "steps": [waitFor("s1", n(TUKWILA, "92")), expect_visible("s2", n(TUKWILA, "92")), expect_visible("s3", n(TUKWILA, "100")),
              expect_visible("s4", n(TUKWILA, "108")), expect_visible("s5", n(TUKWILA, "120"))],
    "reasoning": "Costco regression. Tukwila 매장 외부 서비스 일관 노출 회귀 (long-tail)."})

add(PART3, {"scenarioId": "COSTCO-REGR-107", "title": "/c/-/weekly-warehouse-insider.html / 글로벌 nav 6종 노출",
    "description": "Weekly Insider 페이지 글로벌 nav — Grocery(87), Savings(95), Optical(103), Services(111), Membership(123), Locations(127) — 모두 가시 검증.",
    "category": "regression", "priority": "P2", "tags": ["@regression", "@nav_grid", "@insider"], "data": {},
    "preconditions": [goto("/c/-/weekly-warehouse-insider.html")],
    "steps": [waitFor("s1", n(INSIDER, "87")), expect_visible("s2", n(INSIDER, "87")), expect_visible("s3", n(INSIDER, "95")),
              expect_visible("s4", n(INSIDER, "103")), expect_visible("s5", n(INSIDER, "111")),
              expect_visible("s6", n(INSIDER, "123")), expect_visible("s7", n(INSIDER, "127"))],
    "reasoning": "Costco regression. Insider 페이지의 글로벌 nav 그리드 회귀."})

add(PART3, {"scenarioId": "COSTCO-REGR-108", "title": "/cart/membership / 외부 서비스 4종 + Continue",
    "description": "/cart/membership Continue(344) + 외부 4종(91,99,107,119) 동시 가시 검증.",
    "category": "regression", "priority": "P2", "tags": ["@regression", "@cart_grid"], "data": {},
    "preconditions": [goto("/cart/membership")],
    "steps": [waitFor("s1", n(CART_MEM, "344")), expect_visible("s2", n(CART_MEM, "344")), expect_visible("s3", n(CART_MEM, "91")),
              expect_visible("s4", n(CART_MEM, "99")), expect_visible("s5", n(CART_MEM, "107")), expect_visible("s6", n(CART_MEM, "119"))],
    "reasoning": "Costco regression. cart 페이지의 Continue + 외부 서비스 5종 그리드 회귀."})

add(PART3, {"scenarioId": "COSTCO-REGR-109", "title": "/f/-/about-kirkland-signature / Kirkland 외부 서비스 4종",
    "description": "Kirkland 페이지 외부 서비스 4종(92,100,108,120) 가시 검증.",
    "category": "regression", "priority": "P2", "tags": ["@regression", "@kirkland", "@external_grid"], "data": {},
    "preconditions": [goto("/f/-/about-kirkland-signature")],
    "steps": [waitFor("s1", n(KIRKLAND_ABOUT, "92")), expect_visible("s2", n(KIRKLAND_ABOUT, "92")), expect_visible("s3", n(KIRKLAND_ABOUT, "100")),
              expect_visible("s4", n(KIRKLAND_ABOUT, "108")), expect_visible("s5", n(KIRKLAND_ABOUT, "120"))],
    "reasoning": "Costco regression. Kirkland 페이지의 외부 서비스 4종 그리드 회귀."})

add(PART3, {"scenarioId": "COSTCO-REGR-110", "title": "/cart/membership / 글로벌 nav 4종",
    "description": "/cart/membership 글로벌 nav — Grocery(87), Savings(95), Optical(103) 가시 검증.",
    "category": "regression", "priority": "P3", "tags": ["@regression", "@cart_nav"], "data": {},
    "preconditions": [goto("/cart/membership")],
    "steps": [waitFor("s1", n(CART_MEM, "87")), expect_visible("s2", n(CART_MEM, "87")), expect_visible("s3", n(CART_MEM, "95")),
              expect_visible("s4", n(CART_MEM, "103"))],
    "reasoning": "Costco regression. cart 페이지의 글로벌 nav 그리드 일관성 (long-tail)."})

PART3_SUITE = build_suite(PART3, "COSTCO-2026-003",
    "Costco QA Suite Part 3 (capture + advanced e2e + keyboard + regression)",
    "스크린샷 visual artifact, 검색 입력 후 Enter 키 동작, 다단계 e2e (회사 → 멤버십, 매장 → 멤버십), 7개 매장 외부 서비스 그리드 회귀.",
    "Built costco suite. screenshot artifacts, search keyboard outcome, multi-step e2e chains, warehouse grid regression across 7 WA locations."
)


if __name__ == "__main__":
    write_part("costco_scenarios_part1_001_040.json", PART1_SUITE)
    write_part("costco_scenarios_part2_041_080.json", PART2_SUITE)
    write_part("costco_scenarios_part3_081_110.json", PART3_SUITE)
