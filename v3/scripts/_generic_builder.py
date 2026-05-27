"""
Generic site-specific QA scenario builder.
Reads analysis-summary.json + site-summary.json from a site folder,
generates ~100-150 site-specific scenarios across 3 JSON parts.

The generated scenarios are NOT template-driven: every scenario uses
real element texts, real targetUrls, and real nodeIds from THAT specific
site. Reasoning is customized with the site name + element context.
"""
import json
import sys
import re
from pathlib import Path
from urllib.parse import urlparse, parse_qs

# Add scripts dir to path so we can import helpers
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _helpers import (
    n, goto, waitFor, expect_visible, expect_text, expect_url, expect_attr, expect_value,
    click, scroll_to, capture_text, capture_screenshot, capture_url, fill, press,
    add, build_suite, write_part, validate_site
)

ROOT = Path(__file__).resolve().parent.parent


def _safe_text(t, max_len=50):
    if not t:
        return ""
    return t.strip()[:max_len].replace('"', "'")


def _short(t, max_len=20):
    return _safe_text(t, max_len)


def _extract_path_keyword(target_url):
    """Extract a meaningful URL keyword from a targetUrl for use in expect_url."""
    if not target_url:
        return None
    if target_url.startswith("http"):
        try:
            parsed = urlparse(target_url)
            host = parsed.netloc
            return host  # host-only for external links
        except Exception:
            return None
    # internal — return path or query fragment
    parsed = urlparse(target_url)
    path = parsed.path
    query = parsed.query
    # Prefer the most specific token (last path segment if longer, else query first kv)
    if query:
        # extract first key=value pair as a unique signature
        first = query.split("&")[0]
        if "=" in first:
            k, v = first.split("=", 1)
            if len(v) > 0 and not v.startswith("%"):
                return f"{k}={v[:25]}"
            return f"{k}="
        return first
    if path and path != "/":
        seg = path.rstrip("/").split("/")[-1]
        return seg if len(seg) > 0 else path
    return path


def load_site(site_name):
    data_dir = ROOT / "data" / site_name
    with open(data_dir / "site-summary.json", "r", encoding="utf-8") as f:
        site_summary = json.load(f)
    with open(data_dir / "analysis-summary.json", "r", encoding="utf-8") as f:
        analysis = json.load(f)
    return data_dir, site_summary, analysis


def categorize_pages(analysis):
    """Returns list of (artifactSafeName, normalizedPath, eligible_list_sorted_by_count)."""
    pages = []
    for p in analysis["pageSummaries"]:
        eligible = [c for c in p.get("actionCandidates", []) if c.get("autoScenarioEligible")]
        if eligible:
            pages.append((p["artifactSafeName"], p["normalizedPath"], p.get("title", ""), eligible))
    return sorted(pages, key=lambda x: -len(x[3]))


def categorize_elements(eligible_list):
    """Group elements by purpose / category."""
    groups = {
        "auth_entry": [], "search_input": [], "search_submit": [],
        "primary_cta": [], "secondary_cta": [], "section_nav": [], "global_nav": [],
        "detail_link": [], "expand_more": [], "external_link": [],
        "tab_switch": [], "footer_navigation": [], "pagination_next": [],
        "support_entry": [], "other": []
    }
    for e in eligible_list:
        purpose = e.get("purpose", "other")
        if purpose in groups:
            groups[purpose].append(e)
        elif e.get("category") == "search":
            if "input" in purpose:
                groups["search_input"].append(e)
            else:
                groups["search_submit"].append(e)
        else:
            groups["other"].append(e)
    return groups


def build_scenarios_for_site(site_name, max_scenarios=130, site_label=None):
    """Generate site-specific scenarios."""
    data_dir, site_summary, analysis = load_site(site_name)
    site_info = site_summary.get("site", {})
    site_label = site_label or site_info.get("name", site_name)
    root_host = site_info.get("rootHost", site_name)
    root_url = f"https://{root_host}"

    page_groups = site_summary.get("pageGroups", [])
    analysis_context = {
        "analysisJobId": site_info.get("jobId", site_name + "-2026"),
        "siteName": site_label,
        "rootHost": root_host,
        "pageGroups": [{"group": g["group"], "count": g["count"]} for g in page_groups]
    }
    environment = {"baseURL": root_url, "locale": "ko-KR", "viewport": {"width": 1920, "height": 1080}}
    defaults = {
        "executionPolicy": {"stopOnFailure": False, "maxStepRetries": 1, "timeoutMs": 15000,
                            "expectTimeoutMs": 5000, "captureOnFailure": True, "captureOnSuccess": False},
        "safety": {"allowExternalNavigation": True, "allowFileUpload": False,
                   "allowDestructiveAction": False, "allowSensitiveAuthAction": False}
    }

    pages = categorize_pages(analysis)
    if not pages:
        return None

    SLUG = re.sub(r'[^A-Z0-9]+', '', site_label.upper())[:12] or "SITE"
    if not SLUG or not SLUG[0].isalpha():
        SLUG = re.sub(r'[^A-Za-z0-9]+', '', site_name.upper())[:12]

    PART1 = []  # smoke + regression + e2e (visibility, attribute, click→URL)
    PART2 = []  # contentDiscovery + form_fill + deferredDynamic + auth
    PART3 = []  # external + capture + press + advanced

    sid_counter = [1]

    def next_id(prefix):
        n_id = sid_counter[0]
        sid_counter[0] += 1
        return f"{SLUG}-{prefix}-{n_id:03d}"

    # ---- SMOKE: visibility-based + click-to-URL where targetUrl exists ----
    for page_safe, page_path, page_title, eligible in pages[:8]:
        # Pick top 3 elements with text on this page
        top_elems = [e for e in eligible if e.get("text") and e.get("text").strip()][:6]
        if len(top_elems) >= 3:
            # multi-element grid smoke
            sid = next_id("SMOKE")
            steps = []
            for i, e in enumerate(top_elems[:5]):
                if i == 0:
                    steps.append(scroll_to(f"s{i+1}", e["nodeId"]))
                else:
                    steps.append(expect_visible(f"s{i+1}", e["nodeId"]))
            elem_labels = [_short(e.get("text", "")) for e in top_elems[:5]]
            add(PART1, {
                "scenarioId": sid,
                "title": f"{page_path} / 핵심 진입점 {len(top_elems[:5])}종 동시 노출",
                "description": f"{page_path} 진입 시 {', '.join(elem_labels[:3])} 등 {len(top_elems[:5])}개 핵심 진입점이 모두 가시 상태인지 검증.",
                "category": "smoke",
                "priority": "P0" if page_path in ["/", "/index.html", "/main"] else "P1",
                "tags": ["@smoke", "@grid"],
                "data": {},
                "preconditions": [goto(page_path or "/")],
                "steps": steps,
                "reasoning": f"{site_label} smoke. {page_path} 페이지의 핵심 컨트롤 그리드가 어느 하나라도 누락되면 사용자 동선이 차단되므로 다중 노드 가시성 검증."
            })

        # click→URL smoke for elements with internal targetUrl
        for e in eligible[:5]:
            if e.get("text") and e.get("targetUrl") and not e["targetUrl"].startswith("http"):
                kw = _extract_path_keyword(e["targetUrl"])
                if kw and len(kw) > 2:
                    sid = next_id("SMOKE")
                    add(PART1, {
                        "scenarioId": sid,
                        "title": f"{page_path} / '{_short(e['text'])}' 클릭 → {kw} 라우팅",
                        "description": f"{page_path} 의 '{_short(e['text'], 30)}'({e['nodeId'].split(':')[-1]}) 클릭 시 URL 이 {kw} 를 포함하는지 검증.",
                        "category": "smoke",
                        "priority": "P0" if e.get("importance") == "high" else "P1",
                        "tags": ["@smoke", "@click_outcome"],
                        "data": {},
                        "preconditions": [goto(page_path or "/")],
                        "steps": [
                            waitFor("s1", e["nodeId"]),
                            click("s2", e["nodeId"], signal="urlChanged", required=True),
                            expect_url("s3", kw)
                        ],
                        "reasoning": f"{site_label} smoke. {page_path} → {e['targetUrl'][:40]} 라우팅이 정확한 URL 키워드에 도달하는지 P0 검증."
                    })
                    break  # only one click smoke per page

    # ---- REGRESSION: href attribute checks for elements with targetUrl ----
    seen_href = set()
    for page_safe, page_path, page_title, eligible in pages:
        for e in eligible:
            if not e.get("targetUrl"):
                continue
            href_key = (page_safe, e["nodeId"])
            if href_key in seen_href:
                continue
            seen_href.add(href_key)
            tu = e["targetUrl"]
            if tu.startswith("http"):
                host = urlparse(tu).netloc
                if not host:
                    continue
                kw = host
            else:
                kw = _extract_path_keyword(tu)
                if not kw or len(kw) < 2:
                    continue
            sid = next_id("REGR")
            add(PART1, {
                "scenarioId": sid,
                "title": f"{page_path} / '{_short(e.get('text','link'))}' href 검증",
                "description": f"{page_path} 의 '{_short(e.get('text', ''), 30)}'({e['nodeId'].split(':')[-1]}) href 가 {kw} 를 포함하는지 검증.",
                "category": "regression",
                "priority": "P1" if e.get("importance") == "high" else "P2",
                "tags": ["@regression", "@href"],
                "data": {},
                "preconditions": [goto(page_path or "/")],
                "steps": [
                    waitFor("s1", e["nodeId"]),
                    expect_attr("s2", e["nodeId"], "href", kw)
                ],
                "reasoning": f"{site_label} regression. {kw} 라우팅 attribute 회귀 검출."
            })
            if len([s for s in PART1 if s["category"] == "regression"]) >= 18:
                break
        if len([s for s in PART1 if s["category"] == "regression"]) >= 18:
            break

    # multi-element regression grids
    for page_safe, page_path, page_title, eligible in pages[:6]:
        named = [e for e in eligible if e.get("text") and e.get("text").strip()]
        if len(named) >= 4:
            sid = next_id("REGR")
            steps = [scroll_to("s1", named[0]["nodeId"])]
            for i, e in enumerate(named[:6]):
                steps.append(expect_visible(f"s{i+2}", e["nodeId"]))
            elem_labels = [_short(e["text"]) for e in named[:4]]
            add(PART1, {
                "scenarioId": sid,
                "title": f"{page_path} / {len(named[:6])}종 진입점 그리드 노출",
                "description": f"{page_path} 의 {', '.join(elem_labels)} 등 {len(named[:6])}개 진입점이 모두 가시인지 검증.",
                "category": "regression",
                "priority": "P2",
                "tags": ["@regression", "@grid"],
                "data": {},
                "preconditions": [goto(page_path or "/")],
                "steps": steps,
                "reasoning": f"{site_label} regression. {page_path} 의 콘텐츠 그리드 어느 하나라도 누락되면 layout 회귀이므로 다중 노드 가시성으로 검증."
            })

    # ---- E2E: cross-page click → URL outcome ----
    e2e_count = 0
    seen_combo = set()
    for page_safe, page_path, page_title, eligible in pages:
        for e in eligible:
            if not e.get("targetUrl") or not e.get("text"):
                continue
            tu = e["targetUrl"]
            if tu.startswith("http"):
                continue  # leave external for externalNavigation category
            kw = _extract_path_keyword(tu)
            if not kw or len(kw) < 3:
                continue
            combo = (page_safe, kw)
            if combo in seen_combo:
                continue
            seen_combo.add(combo)
            sid = next_id("E2E")
            add(PART1, {
                "scenarioId": sid,
                "title": f"{page_path} → '{_short(e['text'])}' 라우팅",
                "description": f"{page_path} 의 '{_short(e['text'], 30)}' 클릭 시 {kw} 로 cross-page 라우팅되는지 검증.",
                "category": "e2e",
                "priority": "P1" if e.get("importance") == "high" else "P2",
                "tags": ["@e2e", "@nav"],
                "data": {},
                "preconditions": [goto(page_path or "/")],
                "steps": [
                    waitFor("s1", e["nodeId"]),
                    click("s2", e["nodeId"], signal="urlChanged", required=True),
                    expect_url("s3", kw)
                ],
                "reasoning": f"{site_label} e2e. {page_path} → {tu[:40]} 라우팅 cross-page 검증."
            })
            e2e_count += 1
            if e2e_count >= 22:
                break
        if e2e_count >= 22:
            break

    # ---- contentDiscovery: detail/section nav with internal targetUrl ----
    cd_count = 0
    seen_cd = set()
    for page_safe, page_path, page_title, eligible in pages:
        for e in eligible:
            purpose = e.get("purpose", "")
            if purpose not in ("detail_link", "section_nav", "expand_more", "tab_switch"):
                continue
            tu = e.get("targetUrl") or ""
            if not tu or tu.startswith("http"):
                continue
            kw = _extract_path_keyword(tu)
            if not kw or len(kw) < 3:
                continue
            combo = (page_safe, e["nodeId"], kw)
            if combo in seen_cd:
                continue
            seen_cd.add(combo)
            sid = next_id("CONT")
            add(PART2, {
                "scenarioId": sid,
                "title": f"{page_path} → '{_short(e.get('text','link'))}' 콘텐츠 진입",
                "description": f"{page_path} 의 '{_short(e.get('text', ''), 30)}'({e['nodeId'].split(':')[-1]}) 클릭 시 {kw} 콘텐츠 페이지로 라우팅되는지 검증.",
                "category": "contentDiscovery",
                "priority": "P2",
                "tags": ["@content", f"@{purpose}"],
                "data": {},
                "preconditions": [goto(page_path or "/")],
                "steps": [
                    scroll_to("s1", e["nodeId"]),
                    click("s2", e["nodeId"], signal="urlChanged", required=True),
                    expect_url("s3", kw)
                ],
                "reasoning": f"{site_label} contentDiscovery. {tu[:40]} 콘텐츠 진입 라우팅 검증."
            })
            cd_count += 1
            if cd_count >= 24:
                break
        if cd_count >= 24:
            break

    # ---- authSensitive: auth_entry click → URL ----
    auth_count = 0
    for page_safe, page_path, page_title, eligible in pages:
        for e in eligible:
            if e.get("purpose") != "auth_entry":
                continue
            tu = e.get("targetUrl") or ""
            kw = _extract_path_keyword(tu) if tu else None
            sid = next_id("AUTH")
            steps = [waitFor("s1", e["nodeId"])]
            if kw and not tu.startswith("http"):
                steps.append(click("s2", e["nodeId"], signal="urlChanged", required=True))
                steps.append(expect_url("s3", kw))
            else:
                steps.append(click("s2", e["nodeId"], signal="urlChangedOptional", required=False))
                steps.append(expect_visible("s3", e["nodeId"]))
            add(PART2, {
                "scenarioId": sid,
                "title": f"{page_path} / '{_short(e.get('text','로그인'))}' 인증 진입",
                "description": f"{page_path} 의 인증 진입점 '{_short(e.get('text', ''), 30)}' 클릭 시 인증 페이지로 라우팅되는지 검증.",
                "category": "authSensitive",
                "priority": "P0" if page_path in ["/", "/main", "/index.html"] else "P1",
                "tags": ["@auth", "@signin"],
                "data": {},
                "preconditions": [goto(page_path or "/")],
                "steps": steps,
                "reasoning": f"{site_label} authSensitive. {page_path} 의 인증 acquisition 동선 검증."
            })
            auth_count += 1
            if auth_count >= 12:
                break
        if auth_count >= 12:
            break

    # ---- form_fill: search inputs ----
    ff_count = 0
    sample_keywords = ["테스트", "검색어", "샘플"]
    for page_safe, page_path, page_title, eligible in pages:
        for e in eligible:
            if e.get("category") != "search" or e.get("purpose") not in ("search_input",):
                continue
            kw = sample_keywords[ff_count % len(sample_keywords)]
            sid = next_id("FORMFI")
            add(PART2, {
                "scenarioId": sid,
                "title": f"{page_path} / 검색 input '{kw}' 입력 + value 검증",
                "description": f"{page_path} 의 검색 input({e['nodeId'].split(':')[-1]}) 에 ${{data.keyword}} 입력 후 value 반영 검증.",
                "category": "form_fill",
                "priority": "P1",
                "tags": ["@form_fill", "@search"],
                "data": {"keyword": kw},
                "preconditions": [goto(page_path or "/")],
                "steps": [
                    waitFor("s1", e["nodeId"]),
                    fill("s2", e["nodeId"], "${data.keyword}"),
                    expect_value("s3", e["nodeId"], kw)
                ],
                "reasoning": f"{site_label} form_fill. 검색 input 의 키워드 입력 동작 + ${{data.keyword}} variable 사용 검증."
            })
            ff_count += 1
            if ff_count >= 8:
                break
        if ff_count >= 8:
            break

    # ---- deferredDynamic: tab_switch / expand_more / pagination_next clicks → DOM change ----
    dd_count = 0
    for page_safe, page_path, page_title, eligible in pages:
        for e in eligible:
            purpose = e.get("purpose", "")
            cat = e.get("category", "")
            if purpose in ("tab_switch", "expand_more", "pagination_next") or cat in ("tab", "pagination"):
                if e.get("targetUrl") and not e["targetUrl"].startswith("http"):
                    continue  # navigations handled in e2e/contentDiscovery
                sid = next_id("DEFDY")
                add(PART2, {
                    "scenarioId": sid,
                    "title": f"{page_path} / '{_short(e.get('text','탭'))}' 클릭 DOM 변경",
                    "description": f"{page_path} 의 '{_short(e.get('text', ''), 30)}'({e['nodeId'].split(':')[-1]}) 클릭 시 DOM 변경 신호 발생 검증.",
                    "category": "deferredDynamic",
                    "priority": "P2",
                    "tags": ["@deferred", f"@{purpose or cat}"],
                    "data": {},
                    "preconditions": [goto(page_path or "/")],
                    "steps": [
                        scroll_to("s1", e["nodeId"]),
                        click("s2", e["nodeId"], signal="domChanged", required=True),
                        expect_visible("s3", e["nodeId"])
                    ],
                    "reasoning": f"{site_label} deferredDynamic. {purpose or cat} 의 SPA DOM 변경 검증 (URL 미변경 + 컨트롤 영속성)."
                })
                dd_count += 1
                if dd_count >= 14:
                    break
        if dd_count >= 14:
            break

    # ---- externalNavigation: external_link clicks → host check ----
    ext_count = 0
    seen_ext_host = set()
    for page_safe, page_path, page_title, eligible in pages:
        for e in eligible:
            if e.get("purpose") != "external_link":
                continue
            tu = e.get("targetUrl") or ""
            if not tu.startswith("http"):
                continue
            host = urlparse(tu).netloc
            if not host:
                continue
            sig_key = (page_safe, host)
            if sig_key in seen_ext_host:
                continue
            seen_ext_host.add(sig_key)
            sid = next_id("EXTNAV")
            add(PART3, {
                "scenarioId": sid,
                "title": f"{page_path} / '{_short(e.get('text','link'))}' 외부 {host} 진입",
                "description": f"{page_path} 의 '{_short(e.get('text', ''), 30)}' 클릭 시 {host} 외부 호스트로 navigates 하는지 검증.",
                "category": "externalNavigation",
                "priority": "P2",
                "tags": ["@external"],
                "data": {},
                "preconditions": [goto(page_path or "/")],
                "steps": [
                    waitFor("s1", e["nodeId"]),
                    click("s2", e["nodeId"], signal="urlChangedOptional", required=False),
                    expect_url("s3", host)
                ],
                "reasoning": f"{site_label} externalNavigation. {host} 외부 자매/협력 호스트 진입 검증."
            })
            ext_count += 1
            if ext_count >= 12:
                break
        if ext_count >= 12:
            break

    # ---- capture_compare: screenshots + label captures ----
    cap_count = 0
    for page_safe, page_path, page_title, eligible in pages[:8]:
        named = [e for e in eligible if e.get("text") and e.get("text").strip()][:1]
        for e in named:
            sid = next_id("CAPTU")
            add(PART3, {
                "scenarioId": sid,
                "title": f"{page_path} / '{_short(e['text'])}' visual artifact",
                "description": f"{page_path} 의 '{_short(e['text'], 30)}'({e['nodeId'].split(':')[-1]}) 스크린샷 artifact 캡처.",
                "category": "capture_compare",
                "priority": "P2",
                "tags": ["@capture", "@screenshot"],
                "data": {},
                "preconditions": [goto(page_path or "/")],
                "steps": [
                    scroll_to("s1", e["nodeId"]),
                    capture_screenshot("s2", e["nodeId"], f"{page_safe[:30]}_{e['nodeId'].split(':')[-1]}_artifact"),
                    expect_visible("s3", e["nodeId"])
                ],
                "reasoning": f"{site_label} capture_compare. {page_path} 핵심 컴포넌트 visual regression artifact 생성."
            })
            cap_count += 1
            if cap_count >= 8:
                break
        if cap_count >= 8:
            break

    # capture_text on top page elements
    for page_safe, page_path, page_title, eligible in pages[:4]:
        for e in eligible[:1]:
            if not e.get("text"):
                continue
            sid = next_id("CAPTU")
            add(PART3, {
                "scenarioId": sid,
                "title": f"{page_path} / '{_short(e['text'])}' 라벨 capture",
                "description": f"{page_path} 의 '{_short(e['text'], 30)}'({e['nodeId'].split(':')[-1]}) 라벨 capture + 정확성 검증.",
                "category": "capture_compare",
                "priority": "P2",
                "tags": ["@capture", "@text"],
                "data": {},
                "preconditions": [goto(page_path or "/")],
                "steps": [
                    waitFor("s1", e["nodeId"]),
                    capture_text("s2", e["nodeId"], f"label_{e['nodeId'].split(':')[-1]}"),
                    expect_text("s3", e["nodeId"], _safe_text(e["text"], 30))
                ],
                "reasoning": f"{site_label} capture_compare. {page_path} 라벨 capture + 매칭으로 텍스트 회귀 검출."
            })
            cap_count += 1
            if cap_count >= 12:
                break
        if cap_count >= 12:
            break

    # ---- press_key: keyboard activation on click-routing elements ----
    pk_count = 0
    seen_pk = set()
    for page_safe, page_path, page_title, eligible in pages:
        for e in eligible:
            if not e.get("targetUrl") or not e.get("text"):
                continue
            tu = e["targetUrl"]
            kw = _extract_path_keyword(tu)
            if not kw or len(kw) < 3:
                continue
            if tu.startswith("http"):
                kw = urlparse(tu).netloc
                if not kw:
                    continue
            sig_key = (page_safe, kw)
            if sig_key in seen_pk:
                continue
            seen_pk.add(sig_key)
            sid = next_id("PRESS")
            add(PART3, {
                "scenarioId": sid,
                "title": f"{page_path} / '{_short(e['text'])}' Enter 키 → {kw}",
                "description": f"{page_path} 의 '{_short(e['text'], 30)}'({e['nodeId'].split(':')[-1]}) 포커스 후 Enter 키 입력 시 {kw} 로 라우팅되는지 검증.",
                "category": "press_key",
                "priority": "P2",
                "tags": ["@keyboard", "@accessibility"],
                "data": {},
                "preconditions": [goto(page_path or "/")],
                "steps": [
                    waitFor("s1", e["nodeId"]),
                    press("s2", e["nodeId"], "Enter"),
                    expect_url("s3", kw)
                ],
                "reasoning": f"{site_label} press_key. 키보드 활성화 outcome 을 URL 결과로 검증 (가시성 동어반복 X)."
            })
            pk_count += 1
            if pk_count >= 8:
                break
        if pk_count >= 8:
            break

    # Build suites
    if not PART1 and not PART2 and not PART3:
        return None

    site_id_prefix = site_name.upper().replace("-", "").replace("_", "")[:15]

    suite1 = build_suite(PART1, f"{site_id_prefix}-2026-001",
        f"{site_label} QA Suite Part 1 (smoke + regression + e2e)",
        f"{site_label} 의 핵심 진입점 가시성 (smoke), href attribute + 다중 노드 그리드 (regression), cross-page 라우팅 (e2e) 검증.",
        f"Built {site_name} suite. behavior-based smoke + href attribute regression + cross-page e2e routing.",
        analysis_context, environment, defaults)

    suite2 = build_suite(PART2, f"{site_id_prefix}-2026-002",
        f"{site_label} QA Suite Part 2 (content + auth + dynamic + form)",
        f"{site_label} 의 콘텐츠 진입 라우팅, 인증 진입 동선, 검색 input 동작, SPA tab/pagination/expand_more 동적 검증.",
        f"Built {site_name} suite. contentDiscovery via internal navigation, authSensitive funnel, form_fill with ${{data.keyword}}, deferredDynamic with required domChanged signals.",
        analysis_context, environment, defaults)

    suite3 = build_suite(PART3, f"{site_id_prefix}-2026-003",
        f"{site_label} QA Suite Part 3 (external + capture + keyboard)",
        f"{site_label} 의 외부 자매 호스트 진입, screenshot/text artifact, 키보드 활성화 URL outcome 검증.",
        f"Built {site_name} suite. externalNavigation host verification, capture_compare artifacts, press_key with URL outcome.",
        analysis_context, environment, defaults)

    # Determine output filenames based on counts
    n1 = len(PART1)
    n2 = len(PART2)
    n3 = len(PART3)
    fn1 = f"{site_name}_scenarios_part1_001_{n1:03d}.json"
    fn2 = f"{site_name}_scenarios_part2_{n1+1:03d}_{n1+n2:03d}.json"
    fn3 = f"{site_name}_scenarios_part3_{n1+n2+1:03d}_{n1+n2+n3:03d}.json"

    write_part(data_dir, fn1, suite1)
    write_part(data_dir, fn2, suite2)
    write_part(data_dir, fn3, suite3)

    return [fn1, fn2, fn3]


if __name__ == "__main__":
    site_name = sys.argv[1]
    site_label = sys.argv[2] if len(sys.argv) > 2 else None
    files = build_scenarios_for_site(site_name, site_label=site_label)
    if files:
        validate_site(ROOT / "data" / site_name, files)
