import json
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "v3" / "data" / "4insure"
FINAL = json.loads((DATA / "final-report.json").read_text(encoding="utf-8"))
SITE = json.loads((DATA / "site-summary.json").read_text(encoding="utf-8"))
OUT = DATA / "analysis-summary_qa_scenarios.json"

by_id = {e["id"]: e for e in FINAL["elements"]}
scenarios = []
used_ids = set()


def ref(node_id):
    return {"nodeId": node_id}


def res():
    return {"preferred": "analysisRef", "strict": False}


def goto(path):
    return {"stepId": "pre-1", "type": "goto", "url": path, "timeoutMs": 15000, "name": "goto step"}


def wait(step_id, node_id, timeout=4000, state="visible"):
    return {
        "stepId": step_id,
        "type": "waitFor",
        "targetRef": ref(node_id),
        "waitFor": {"kind": state},
        "timeoutMs": timeout,
        "resolution": res(),
        "name": "waitFor step",
    }


def expect_visible(step_id, node_id):
    return {
        "stepId": step_id,
        "type": "expect",
        "assertion": {"matcher": "toBeVisible", "targetRef": ref(node_id)},
        "timeoutMs": 5000,
        "name": "expect step",
    }


def expect_text(step_id, node_id, value):
    return {
        "stepId": step_id,
        "type": "expect",
        "assertion": {"matcher": "toContainText", "targetRef": ref(node_id), "value": value},
        "timeoutMs": 5000,
        "name": "expect step",
    }


def expect_value(step_id, node_id, value):
    return {
        "stepId": step_id,
        "type": "expect",
        "assertion": {"matcher": "toHaveValue", "targetRef": ref(node_id), "value": value},
        "timeoutMs": 5000,
        "name": "expect step",
    }


def expect_url(step_id, value):
    return {
        "stepId": step_id,
        "type": "expect",
        "assertion": {"matcher": "toContainURL", "value": value},
        "timeoutMs": 5000,
        "name": "expect step",
    }


def expect_change(step_id, node_id, stored_key):
    return {
        "stepId": step_id,
        "type": "expect",
        "assertion": {"matcher": "toChangeFromStored", "targetRef": ref(node_id), "storedKey": stored_key},
        "timeoutMs": 5000,
        "name": "expect step",
    }


def click(step_id, node_id, signal="urlChangedOptional", required=False):
    return {
        "stepId": step_id,
        "type": "click",
        "targetRef": ref(node_id),
        "expectedSignals": [{"type": signal, "required": required}],
        "timeoutMs": 5000,
        "resolution": res(),
        "name": "click step",
    }


def fill(step_id, node_id, key):
    return {
        "stepId": step_id,
        "type": "fill",
        "targetRef": ref(node_id),
        "input": {"valueTemplate": "${data." + key + "}"},
        "timeoutMs": 5000,
        "resolution": res(),
        "name": "fill step",
    }


def press(step_id, node_id, key):
    return {
        "stepId": step_id,
        "type": "press",
        "targetRef": ref(node_id),
        "key": key,
        "timeoutMs": 5000,
        "resolution": res(),
        "name": "press step",
    }


def capture(step_id, node_id, kind, save_as):
    return {
        "stepId": step_id,
        "type": "capture",
        "targetRef": ref(node_id),
        "capture": {"kind": kind, "saveAs": save_as},
        "timeoutMs": 5000,
        "resolution": res(),
        "name": "capture step",
    }


def capture_url(step_id, node_id, save_as):
    return {
        "stepId": step_id,
        "type": "capture",
        "targetRef": ref(node_id),
        "capture": {"kind": "url", "saveAs": save_as},
        "timeoutMs": 5000,
        "resolution": res(),
        "name": "capture step",
    }


def scroll(step_id, direction="down", amount=900):
    return {
        "stepId": step_id,
        "type": "scroll",
        "scroll": {"direction": direction, "amount": amount},
        "timeoutMs": 5000,
        "name": "scroll step",
    }


def scroll_to(step_id, node_id):
    return {
        "stepId": step_id,
        "type": "scrollToElement",
        "targetRef": ref(node_id),
        "timeoutMs": 5000,
        "resolution": res(),
        "name": "scrollToElement step",
    }


def select(step_id, node_id, value):
    return {
        "stepId": step_id,
        "type": "select",
        "targetRef": ref(node_id),
        "input": {"value": value},
        "timeoutMs": 5000,
        "resolution": res(),
        "name": "select step",
    }


def scenario(sid, title, desc, category, priority, tags, data, pre_path, steps, reasoning):
    return {
        "scenarioId": sid,
        "title": title,
        "description": desc,
        "category": category,
        "priority": priority,
        "tags": tags,
        "data": data,
        "preconditions": [goto(pre_path)],
        "steps": steps,
        "reasoning": reasoning,
    }


def add(s):
    if s["scenarioId"] in used_ids:
        raise ValueError("duplicate scenarioId " + s["scenarioId"])
    used_ids.add(s["scenarioId"])
    scenarios.append(s)


home = "/"
login_path = "/pbiz/mjon/processIdPswdLgnView.do"
sitemap_path = "/pbiz/main/siteMap.do"
eng_main = "/publish/html/eng_site/eng_main.html"

H = {
    "skip_content": "p001_www_4insure_or_kr_:node-3",
    "skip_menu": "p001_www_4insure_or_kr_:node-4",
    "notice_close": "p001_www_4insure_or_kr_:node-16",
    "english": "p001_www_4insure_or_kr_:node-20",
    "chatbot": "p001_www_4insure_or_kr_:node-22",
    "company_login": "p001_www_4insure_or_kr_:node-25",
    "personal_login": "p001_www_4insure_or_kr_:node-26",
    "remote": "p001_www_4insure_or_kr_:node-27",
    "sitemap": "p001_www_4insure_or_kr_:node-28",
    "search_form": "p001_www_4insure_or_kr_:node-34",
    "search_input": "p001_www_4insure_or_kr_:node-36",
    "tab1": "p001_www_4insure_or_kr_:node-158",
    "tab2": "p001_www_4insure_or_kr_:node-160",
    "more": "p001_www_4insure_or_kr_:node-165",
    "manual": "p001_www_4insure_or_kr_:node-215",
    "edu": "p001_www_4insure_or_kr_:node-216",
    "cert_manage": "p001_www_4insure_or_kr_:node-217",
    "footer_select": "p001_www_4insure_or_kr_:node-233",
    "footer_move": "p001_www_4insure_or_kr_:node-234",
}

L = {
    "heading": "p004_www_4insure_or_kr_pbiz_mjon_processIdPswdLgnView_do:node-103",
    "keyboard_notice": "p004_www_4insure_or_kr_pbiz_mjon_processIdPswdLgnView_do:node-111",
    "id_input": "p004_www_4insure_or_kr_pbiz_mjon_processIdPswdLgnView_do:node-134",
    "pw_input": "p004_www_4insure_or_kr_pbiz_mjon_processIdPswdLgnView_do:node-136",
    "login_button": "p004_www_4insure_or_kr_pbiz_mjon_processIdPswdLgnView_do:node-137",
    "join": "p004_www_4insure_or_kr_pbiz_mjon_processIdPswdLgnView_do:node-140",
    "find": "p004_www_4insure_or_kr_pbiz_mjon_processIdPswdLgnView_do:node-142",
    "cert_heading": "p004_www_4insure_or_kr_pbiz_mjon_processIdPswdLgnView_do:node-147",
    "cert_desc": "p004_www_4insure_or_kr_pbiz_mjon_processIdPswdLgnView_do:node-149",
    "cert_register_desc": "p004_www_4insure_or_kr_pbiz_mjon_processIdPswdLgnView_do:node-150",
    "cert_login1": "p004_www_4insure_or_kr_pbiz_mjon_processIdPswdLgnView_do:node-152",
    "cert_login2": "p004_www_4insure_or_kr_pbiz_mjon_processIdPswdLgnView_do:node-154",
    "browser_cert": "p004_www_4insure_or_kr_pbiz_mjon_processIdPswdLgnView_do:node-157",
    "anysign": "p004_www_4insure_or_kr_pbiz_mjon_processIdPswdLgnView_do:node-159",
    "cert_guide": "p004_www_4insure_or_kr_pbiz_mjon_processIdPswdLgnView_do:node-162",
    "personal_go": "p004_www_4insure_or_kr_pbiz_mjon_processIdPswdLgnView_do:node-72",
    "lnb_join": "p004_www_4insure_or_kr_pbiz_mjon_processIdPswdLgnView_do:node-85",
    "lnb_find": "p004_www_4insure_or_kr_pbiz_mjon_processIdPswdLgnView_do:node-87",
    "english": "p004_www_4insure_or_kr_pbiz_mjon_processIdPswdLgnView_do:node-17",
    "sitemap": "p004_www_4insure_or_kr_pbiz_mjon_processIdPswdLgnView_do:node-25",
    "search_input": "p004_www_4insure_or_kr_pbiz_mjon_processIdPswdLgnView_do:node-33",
    "search_button": "p004_www_4insure_or_kr_pbiz_mjon_processIdPswdLgnView_do:node-34",
    "footer_select": "p004_www_4insure_or_kr_pbiz_mjon_processIdPswdLgnView_do:node-228",
    "footer_move": "p004_www_4insure_or_kr_pbiz_mjon_processIdPswdLgnView_do:node-229",
}

S = {
    "heading": "p005_www_4insure_or_kr_pbiz_main_siteMap_do:node-71",
    "subheading": "p005_www_4insure_or_kr_pbiz_main_siteMap_do:node-90",
    "company_login": "p005_www_4insure_or_kr_pbiz_main_siteMap_do:node-69",
    "personal_login": "p005_www_4insure_or_kr_pbiz_main_siteMap_do:node-70",
    "business_member": "p005_www_4insure_or_kr_pbiz_main_siteMap_do:node-99",
    "business_work": "p005_www_4insure_or_kr_pbiz_main_siteMap_do:node-103",
    "establish": "p005_www_4insure_or_kr_pbiz_main_siteMap_do:node-106",
    "business_change": "p005_www_4insure_or_kr_pbiz_main_siteMap_do:node-108",
    "withdraw": "p005_www_4insure_or_kr_pbiz_main_siteMap_do:node-110",
    "durunuri": "p005_www_4insure_or_kr_pbiz_main_siteMap_do:node-112",
    "house_worker": "p005_www_4insure_or_kr_pbiz_main_siteMap_do:node-114",
    "auto_transfer": "p005_www_4insure_or_kr_pbiz_main_siteMap_do:node-116",
    "subscriber_work": "p005_www_4insure_or_kr_pbiz_main_siteMap_do:node-118",
    "acquire": "p005_www_4insure_or_kr_pbiz_main_siteMap_do:node-121",
    "loss": "p005_www_4insure_or_kr_pbiz_main_siteMap_do:node-123",
    "member_change": "p005_www_4insure_or_kr_pbiz_main_siteMap_do:node-125",
    "dependent": "p005_www_4insure_or_kr_pbiz_main_siteMap_do:node-127",
    "leave": "p005_www_4insure_or_kr_pbiz_main_siteMap_do:node-129",
    "salary": "p005_www_4insure_or_kr_pbiz_main_siteMap_do:node-131",
    "job_confirm": "p005_www_4insure_or_kr_pbiz_main_siteMap_do:node-133",
    "bulk": "p005_www_4insure_or_kr_pbiz_main_siteMap_do:node-135",
    "workplace_change": "p005_www_4insure_or_kr_pbiz_main_siteMap_do:node-137",
    "nps_income": "p005_www_4insure_or_kr_pbiz_main_siteMap_do:node-139",
    "regional": "p005_www_4insure_or_kr_pbiz_main_siteMap_do:node-146",
    "regional_acquire": "p005_www_4insure_or_kr_pbiz_main_siteMap_do:node-149",
    "regional_loss": "p005_www_4insure_or_kr_pbiz_main_siteMap_do:node-151",
    "regional_auto": "p005_www_4insure_or_kr_pbiz_main_siteMap_do:node-153",
    "regional_change": "p005_www_4insure_or_kr_pbiz_main_siteMap_do:node-155",
    "regional_status": "p005_www_4insure_or_kr_pbiz_main_siteMap_do:node-158",
    "cert_issue": "p005_www_4insure_or_kr_pbiz_main_siteMap_do:node-168",
    "cert_history": "p005_www_4insure_or_kr_pbiz_main_siteMap_do:node-171",
    "cert_fact": "p005_www_4insure_or_kr_pbiz_main_siteMap_do:node-174",
    "forms": "p005_www_4insure_or_kr_pbiz_main_siteMap_do:node-181",
    "laws": "p005_www_4insure_or_kr_pbiz_main_siteMap_do:node-184",
    "etc_docs": "p005_www_4insure_or_kr_pbiz_main_siteMap_do:node-187",
    "dictionary": "p005_www_4insure_or_kr_pbiz_main_siteMap_do:node-190",
    "faq": "p005_www_4insure_or_kr_pbiz_main_siteMap_do:node-197",
    "qna": "p005_www_4insure_or_kr_pbiz_main_siteMap_do:node-203",
    "notice": "p005_www_4insure_or_kr_pbiz_main_siteMap_do:node-216",
    "branch": "p005_www_4insure_or_kr_pbiz_main_siteMap_do:node-219",
    "calculator": "p005_www_4insure_or_kr_pbiz_main_siteMap_do:node-222",
    "hospital": "p005_www_4insure_or_kr_pbiz_main_siteMap_do:node-225",
    "related": "p005_www_4insure_or_kr_pbiz_main_siteMap_do:node-235",
    "manual": "p005_www_4insure_or_kr_pbiz_main_siteMap_do:node-257",
    "education": "p005_www_4insure_or_kr_pbiz_main_siteMap_do:node-259",
    "error_helper": "p005_www_4insure_or_kr_pbiz_main_siteMap_do:node-261",
    "footer_select": "p005_www_4insure_or_kr_pbiz_main_siteMap_do:node-367",
}


def add_baseline_scenarios():
    smoke_items = [
        ("HOME-LOAD", home, H["company_login"], "홈 화면 사업장 로그인 CTA", "사업장 로그인"),
        ("HOME-SITEMAP", home, H["sitemap"], "홈 화면 사이트맵 진입점", "사이트맵"),
        ("HOME-SEARCH", home, H["search_input"], "홈 헤더 통합검색 입력창", None),
        ("LOGIN-LOAD", login_path, L["heading"], "사업장 회원 로그인 화면 제목", "사업장 회원 로그인"),
        ("LOGIN-CERT", login_path, L["cert_heading"], "공동인증서 로그인 영역", "공인인증서"),
        ("LOGIN-KEYBOARD", login_path, L["keyboard_notice"], "키보드보안 안내 문구", "키보드보안"),
        ("SITEMAP-LOAD", sitemap_path, S["heading"], "사이트맵 제목", "사이트맵"),
        ("SITEMAP-BUSINESS", sitemap_path, S["business_work"], "사이트맵 사업자업무 섹션", "사업자업무"),
        ("ENG-LOAD", eng_main, "p003_www_4insure_or_kr_publish_html_eng_site_eng_main_html:node-74", "영문 메인 주요 제목", None),
        ("ENG-SITEMAP", "/publish/html/eng_site/eng_sitemap.html", "p021_www_4insure_or_kr_publish_html_eng_site_eng_sitemap_html:node-42", "영문 사이트맵 제목", None),
        ("FAQ-LOAD", "/publish/html/eng_site/eng_sub05_1.html", "p031_www_4insure_or_kr_publish_html_eng_site_eng_sub05_1_html:node-42", "영문 FAQ 기본 페이지", "FAQ"),
        ("NEEDCERT-LOAD", "/pbiz/cmmn/commMsg.do?msgCd=needCert&url=/pbiz/mjon/processIdPswdLgnView.do&forwardPage=/pbiz/clbp/bplcMbrSubMn.do", "p006_www_4insure_or_kr_pbiz_clbp_bplcMbrSubMn_do:node-62", "인증 필요 처리결과 화면", "처리결과"),
    ]
    for i, (_, path, node, label, text) in enumerate(smoke_items, 1):
        steps = [wait("s1", node), expect_visible("s2", node)]
        if text:
            steps.append(expect_text("s3", node, text))
        add(scenario(f"4INSURE-SMOKE-{i:03d}", f"{label} 기본 노출 확인", f"{path} 진입 시 {label}이 정상적으로 노출되는지 확인한다.", "smoke", "P0", ["@smoke", "@baseline"], {}, path, steps, f"4insure smoke baseline. {label}은 사용자가 주요 업무로 진입하기 전 확인해야 하는 핵심 화면/요소이므로 waitFor와 visible/text 검증을 사용한다."))


def add_regression_scenarios():
    targets = [
        (home, H["english"], "English 전환 버튼", "English"),
        (home, H["chatbot"], "국민비서 구삐 버튼", "국민비서"),
        (home, H["remote"], "원격지원 버튼", "원격지원"),
        (home, H["skip_content"], "본문 바로가기", "본문"),
        (home, H["skip_menu"], "메뉴 바로가기", "메뉴"),
        (home, H["manual"], "이용매뉴얼 e-book", "이용매뉴얼"),
        (home, H["edu"], "4대 사회보험 교육", "교육"),
        (home, H["cert_manage"], "공동인증서 관리", "공동인증서"),
        (login_path, L["english"], "로그인 화면 English 버튼", "English"),
        (login_path, L["sitemap"], "로그인 화면 사이트맵 버튼", "사이트맵"),
        (login_path, L["join"], "회원가입 보조 링크", "회원가입"),
        (login_path, L["find"], "아이디/비밀번호 찾기 링크", "아이디"),
        (login_path, L["browser_cert"], "브라우저 인증서 안내 버튼", None),
        (login_path, L["anysign"], "AnySign 오류 안내 버튼", None),
        (login_path, L["cert_guide"], "공동인증서 이용안내 버튼", None),
        (sitemap_path, S["forms"], "서식 자료실 링크", "서식"),
        (sitemap_path, S["faq"], "자주 묻는 질문 링크", "자주"),
        (sitemap_path, S["calculator"], "4대 사회보험료 모의계산 링크", "모의계산"),
    ]
    for i, (path, node, label, text) in enumerate(targets, 1):
        steps = [scroll_to("s1", node), wait("s2", node), expect_visible("s3", node)]
        if text:
            steps.append(expect_text("s4", node, text))
        add(scenario(f"4INSURE-REGRE-{i:03d}", f"{label} 회귀 확인", f"{path}에서 {label}이 사라지거나 텍스트가 깨지지 않는지 확인한다.", "regression", "P1" if i > 5 else "P0", ["@regression", "@navigation"], {}, path, steps, f"4insure regression. {label}은 공통 내비게이션 또는 반복 사용되는 지원 링크라서 scrollToElement, waitFor, visible/text 조합으로 회귀를 잡는다."))


def add_e2e_scenarios():
    main_ctas = [
        (H["company_login"], "사업장 로그인", "processIdPswdLgnView"),
        (H["english"], "영문 사이트", "eng_site"),
        (H["sitemap"], "사이트맵", "siteMap"),
        ("p001_www_4insure_or_kr_:node-104", "자격취득 신고", "needCert"),
        ("p001_www_4insure_or_kr_:node-106", "자격상실 신고", "needCert"),
        ("p001_www_4insure_or_kr_:node-115", "사업장 성립신고", "needCert"),
        ("p001_www_4insure_or_kr_:node-119", "사업장 탈퇴신고", "needCert"),
        ("p001_www_4insure_or_kr_:node-121", "두루누리 보험료지원", "needCert"),
        ("p001_www_4insure_or_kr_:node-122", "자동이체 신청", "needCert"),
        ("p001_www_4insure_or_kr_:node-124", "가사근로자 보험료지원", "needCert"),
    ]
    for i, (node, label, expected) in enumerate(main_ctas, 1):
        steps = [wait("s1", node), click("s2", node), expect_url("s3", expected)]
        add(scenario(f"4INSURE-E2E-MAIN-{i:03d}", f"메인에서 {label} 진입 플로우", f"메인 화면에서 {label}을 선택했을 때 목적 업무 또는 인증 안내 흐름으로 이어지는지 확인한다.", "e2e", "P0" if i <= 3 else "P1", ["@e2e", "@main_flow"], {}, home, steps, f"4insure e2e. {label}은 홈의 핵심 업무 진입점이므로 click 후 URL 또는 인증 안내 흐름의 구체 문자열을 확인한다."))

    sitemap_e2e = [
        (S["acquire"], "가입자 자격취득", "memvQlfcAcqs"),
        (S["loss"], "가입자 자격상실", "memvQlfcLos"),
        (S["dependent"], "피부양자 신고", "memDpnt"),
        (S["salary"], "보수월액 변경", "bplcPyMamt"),
        (S["cert_issue"], "증명서 신청/발급", "cert"),
        (S["cert_history"], "증명서 신청 이력조회", "Cerf"),
        (S["branch"], "기관 지사찾기", "Brof"),
        (S["manual"], "이용 매뉴얼", "utztn"),
    ]
    for i, (node, label, expected) in enumerate(sitemap_e2e, 1):
        steps = [scroll_to("s1", node), wait("s2", node), click("s3", node), expect_url("s4", expected)]
        add(scenario(f"4INSURE-E2E-SITEMAP-{i:03d}", f"사이트맵에서 {label} 이동", f"사이트맵의 {label} 링크가 해당 업무/안내 경로로 연결되는지 확인한다.", "e2e", "P1", ["@e2e", "@sitemap"], {}, sitemap_path, steps, "4insure e2e. 사이트맵은 깊은 업무 진입의 백업 경로이므로 scroll, click, URL substring 검증으로 링크 단절을 탐지한다."))


def add_auth_scenarios():
    nav_cases = [
        (home, H["company_login"], "사업장 로그인 헤더 진입", "processIdPswdLgnView"),
        (home, H["personal_login"], "개인 로그인 SSO 진입", "main"),
        (login_path, L["personal_go"], "개인 비회원 로그인 바로가기", "main"),
        (login_path, L["lnb_join"], "좌측 회원가입 메뉴", "mbrJoin"),
        (login_path, L["lnb_find"], "아이디찾기/비밀번호재등록 메뉴", "idSrch"),
        (sitemap_path, S["company_login"], "사이트맵 사업장 회원 로그인", "processIdPswdLgnView"),
        (sitemap_path, S["personal_login"], "사이트맵 개인 비회원 로그인", "main"),
        (sitemap_path, S["regional"], "지역가입자 업무 보호 진입", "clas"),
    ]
    for i, (path, node, label, expected) in enumerate(nav_cases, 1):
        steps = [wait("s1", node), click("s2", node), expect_url("s3", expected)]
        add(scenario(f"4INSURE-AUTHS-NAV-{i:03d}", f"{label} 인증 경로 확인", f"{label} 선택 시 비인증 사용자가 올바른 인증 또는 회원 흐름으로 이동하는지 확인한다.", "authSensitive", "P1", ["@auth", "@navigation"], {}, path, steps, f"4insure authSensitive. 인증 진입점은 민감 흐름이므로 click 이후 URL에 로그인/회원/업무 경로 단서가 남는지 확인한다."))

    form_cases = [
        ({"userId": "qa_company_001", "password": "WrongPw!234"}, "ID/PW 오입력 로그인 방어", [fill("s1", L["id_input"], "userId"), fill("s2", L["pw_input"], "password"), click("s3", L["login_button"], "domChangedOptional"), expect_visible("s4", L["login_button"])]),
        ({"userId": "qa_company_001"}, "비밀번호 미입력 제출 방어", [fill("s1", L["id_input"], "userId"), click("s2", L["login_button"], "domChangedOptional"), expect_visible("s3", L["pw_input"])]),
        ({"password": "WrongPw!234"}, "아이디 미입력 제출 방어", [fill("s1", L["pw_input"], "password"), click("s2", L["login_button"], "domChangedOptional"), expect_visible("s3", L["id_input"])]),
        ({"userId": "qa_company_001", "password": "WrongPw!234"}, "Enter 키 로그인 제출 방어", [fill("s1", L["id_input"], "userId"), fill("s2", L["pw_input"], "password"), press("s3", L["pw_input"], "Enter"), expect_visible("s4", L["login_button"])]),
    ]
    for i, (data, label, steps) in enumerate(form_cases, 1):
        add(scenario(f"4INSURE-AUTHS-FORM-{i:03d}", label, f"사업장 로그인 폼에서 {label} 시 실제 인증 없이 입력/오류 처리 흐름이 유지되는지 확인한다.", "authSensitive", "P1", ["@auth", "@login_form"], data, login_path, steps, "4insure authSensitive. 로그인 검증은 실제 성공 인증 대신 입력값과 제출 후 화면 안정성을 확인해 보안 민감 동작을 안전하게 점검한다."))

    cert_cases = [
        (L["cert_login1"], "사업장 공동인증서 로그인 버튼"),
        (L["cert_login2"], "공동인증서 추가 로그인 버튼"),
        (L["browser_cert"], "브라우저 인증서 안내"),
        (L["anysign"], "AnySign 오류 안내"),
    ]
    for i, (node, label) in enumerate(cert_cases, 1):
        steps = [scroll_to("s1", node), wait("s2", node), click("s3", node, "domChangedOptional"), expect_visible("s4", L["cert_heading"])]
        add(scenario(f"4INSURE-AUTHS-CERT-{i:03d}", f"{label} 인증 보조 흐름", f"{label} 선택 시 공동인증서 안내 영역이 유지되고 인증 보조 UI가 깨지지 않는지 확인한다.", "authSensitive", "P2", ["@auth", "@certificate"], {}, login_path, steps, "4insure authSensitive. 공동인증서/보안 프로그램 관련 버튼은 환경 의존성이 높으므로 domChangedOptional과 핵심 안내 영역 가시성으로 안전하게 검증한다."))


def add_content_scenarios():
    content_links = [
        (S["business_member"], "사업장회원 섹션"),
        (S["forms"], "서식 자료실"),
        (S["laws"], "법령 자료실"),
        (S["etc_docs"], "기타 자료실"),
        (S["dictionary"], "용어사전"),
        (S["faq"], "자주 묻는 질문"),
        (S["qna"], "묻고 답하기"),
        (S["notice"], "기관별 공지사항"),
        (S["hospital"], "의료 기관 찾기"),
        (S["related"], "관련사이트"),
        (S["error_helper"], "오류해결도우미"),
    ]
    for i, (node, label) in enumerate(content_links, 1):
        steps = [scroll_to("s1", node), capture("s2", node, "text", f"contentLabel{i}"), click("s3", node), capture_url("s4", node, f"contentUrl{i}")]
        add(scenario(f"4INSURE-CONTD-SITEMAP-{i:03d}", f"사이트맵 콘텐츠 탐색: {label}", f"사이트맵에서 {label}을 통해 자료/안내 콘텐츠로 접근 가능한지 확인한다.", "contentDiscovery", "P1", ["@content", "@sitemap"], {}, sitemap_path, steps, f"4insure contentDiscovery. {label}은 사용자가 업무 전 필요한 정보를 찾는 경로라서 label capture 후 이동 URL을 캡처한다."))

    eng_content = [
        ("p003_www_4insure_or_kr_publish_html_eng_site_eng_main_html:node-77", "National Pension Service"),
        ("p003_www_4insure_or_kr_publish_html_eng_site_eng_main_html:node-79", "National Health Insurance Corporation"),
        ("p003_www_4insure_or_kr_publish_html_eng_site_eng_main_html:node-81", "Ministry of Employment & Labor"),
        ("p003_www_4insure_or_kr_publish_html_eng_site_eng_main_html:node-83", "Korea Workers' Compensation & Welfare Service"),
    ]
    for i, (node, label) in enumerate(eng_content, 1):
        steps = [scroll_to("s1", node), wait("s2", node), click("s3", node), expect_url("s4", "eng_sub02")]
        add(scenario(f"4INSURE-CONTD-ENG-{i:03d}", f"영문 기관 소개 탐색: {label}", f"영문 메인에서 {label} 소개 페이지로 이동할 수 있는지 확인한다.", "contentDiscovery", "P1", ["@content", "@english"], {}, eng_main, steps, "4insure contentDiscovery. 영문 사용자가 4대 보험 기관 설명을 찾는 핵심 경로라서 기관별 CTA 이동을 검증한다."))


def add_form_and_data_scenarios():
    search_inputs = [
        (home, H["search_input"], H["search_form"], "보험료 계산"),
        (home, H["search_input"], H["search_form"], "증명서 발급"),
        (home, H["search_input"], H["search_form"], "자격취득 신고"),
        (login_path, L["search_input"], L["search_button"], "공동인증서"),
        (login_path, L["search_input"], L["search_button"], "비밀번호 재등록"),
        (login_path, L["search_input"], L["search_button"], "AnySign 오류"),
    ]
    for i, (path, input_node, submit_node, keyword) in enumerate(search_inputs, 1):
        data = {"keyword": keyword}
        steps = [wait("s1", input_node), fill("s2", input_node, "keyword"), expect_value("s3", input_node, keyword), click("s4", submit_node)]
        add(scenario(f"4INSURE-FORMFI-SEARCH-{i:03d}", f"통합검색 입력값 유지: {keyword}", f"{path}의 통합검색에 '{keyword}'를 입력했을 때 입력값이 유지되고 제출 동작이 발생하는지 확인한다.", "form_fill", "P1", ["@form_fill", "@search"], data, path, steps, "4insure form_fill. 검색은 공공 민원 사용자의 주요 탐색 수단이므로 실제 키워드를 data로 주입하고 toHaveValue로 입력값을 검증한다."))

    login_fill_cases = [
        ({"userId": "qa_company_001"}, [fill("s1", L["id_input"], "userId"), expect_value("s2", L["id_input"], "qa_company_001")], "사업장 ID 단일 입력"),
        ({"password": "WrongPw!234"}, [fill("s1", L["pw_input"], "password"), expect_value("s2", L["pw_input"], "WrongPw!234")], "비밀번호 단일 입력"),
        ({"userId": "qa_company_001", "password": "WrongPw!234"}, [fill("s1", L["id_input"], "userId"), fill("s2", L["pw_input"], "password"), expect_value("s3", L["id_input"], "qa_company_001"), expect_value("s4", L["pw_input"], "WrongPw!234")], "ID/PW 동시 입력"),
        ({"userId": "qa-long-company-user-00000001"}, [fill("s1", L["id_input"], "userId"), expect_value("s2", L["id_input"], "qa-long-company-user-00000001")], "긴 ID 입력 안정성"),
        ({"userId": "qa.company+test@example.com"}, [fill("s1", L["id_input"], "userId"), expect_value("s2", L["id_input"], "qa.company+test@example.com")], "이메일 형태 ID 입력"),
        ({"password": "!@#QaTest2026"}, [fill("s1", L["pw_input"], "password"), expect_value("s2", L["pw_input"], "!@#QaTest2026")], "특수문자 비밀번호 입력"),
    ]
    for i, (data, steps, label) in enumerate(login_fill_cases, 1):
        add(scenario(f"4INSURE-FORMFI-LOGIN-{i:03d}", label, f"사업장 로그인 폼에서 {label}이 정상적으로 입력 필드에 반영되는지 확인한다.", "form_fill", "P1", ["@form_fill", "@login"], data, login_path, steps, "4insure form_fill. 로그인 필드는 인증 전 단계의 핵심 데이터 입력 지점이므로 다양한 실제형 입력값과 toHaveValue matcher로 검증한다."))

    for i, keyword in enumerate(["4대보험 가입", "국민연금", "건강보험", "고용보험"], 1):
        steps = [fill("s1", H["search_input"], "keyword"), expect_value("s2", H["search_input"], keyword), press("s3", H["search_input"], "Enter")]
        add(scenario(f"4INSURE-DATAVA-SEARCH-{i:03d}", f"검색 데이터 변수 변형: {keyword}", f"${{data.keyword}} 값 '{keyword}'로 검색 입력/Enter 제출 흐름을 확인한다.", "data_variable", "P1", ["@data_variable", "@search"], {"keyword": keyword}, home, steps, "4insure data_variable. 같은 검색 플로우라도 보험 업무별 실제 검색어를 분리해 학습 데이터의 입력 다양성을 확보한다."))

    for i, (uid, pw) in enumerate([("qa_company_001", "WrongPw!234"), ("qa_company_한글", "WrongPw!234"), ("qa.company+test@example.com", "P@ssw0rd!"), ("0000000000", "1234567890")], 1):
        steps = [fill("s1", L["id_input"], "userId"), fill("s2", L["pw_input"], "password"), click("s3", L["login_button"], "domChangedOptional"), expect_visible("s4", L["heading"])]
        add(scenario(f"4INSURE-DATAVA-LOGIN-{i:03d}", f"로그인 데이터 변수 변형 {i}", f"${{data.userId}}와 ${{data.password}} 조합으로 사업장 로그인 제출 방어 흐름을 확인한다.", "data_variable", "P1", ["@data_variable", "@auth"], {"userId": uid, "password": pw}, login_path, steps, "4insure data_variable. 로그인 입력 조합을 실제 인증 성공 없이 다양화하여 ID/PW 검증 경계값을 학습 데이터에 반영한다."))


def add_dynamic_external_capture_key_select_scenarios():
    dynamic_cases = [
        (home, H["notice_close"], "공지/상단 영역 닫기", H["notice_close"]),
        (home, H["tab1"], "홈 알림 탭 1 선택", H["tab1"]),
        (home, H["tab2"], "홈 알림 탭 2 선택", H["tab2"]),
        (home, H["more"], "홈 더보기 콘텐츠 확장", H["more"]),
        (home, H["chatbot"], "국민비서 구삐 팝업", H["chatbot"]),
        (home, H["remote"], "원격지원 팝업", H["remote"]),
        (login_path, "p004_www_4insure_or_kr_pbiz_mjon_processIdPswdLgnView_do:node-13", "로그인 화면 토글 닫기", "p004_www_4insure_or_kr_pbiz_mjon_processIdPswdLgnView_do:node-13"),
        (login_path, L["browser_cert"], "브라우저 인증서 도움말 팝업", L["browser_cert"]),
        (login_path, L["anysign"], "AnySign 도움말 팝업", L["anysign"]),
        (sitemap_path, "p005_www_4insure_or_kr_pbiz_main_siteMap_do:node-13", "사이트맵 토글 닫기", "p005_www_4insure_or_kr_pbiz_main_siteMap_do:node-13"),
    ]
    for i, (path, node, label, assert_node) in enumerate(dynamic_cases, 1):
        steps = [wait("s1", node), capture("s2", node, "text", f"dynamicBefore{i}"), click("s3", node, "domChangedOptional"), expect_visible("s4", assert_node)]
        add(scenario(f"4INSURE-DEFDY-{i:03d}", label, f"{label} 상호작용 후 화면이 안정적으로 유지되거나 관련 UI 변화가 발생하는지 확인한다.", "deferredDynamic", "P2", ["@deferred", "@dynamic"], {}, path, steps, "4insure deferredDynamic. 팝업/토글/탭류는 실행 환경 의존성이 있어 domChangedOptional과 기존 요소 가시성으로 안정성을 검증한다."))

    external_cases = [
        ("/publish/html/eng_site/eng_sub02_1.html", "p025_www_4insure_or_kr_publish_html_eng_site_eng_sub02_1_html:node-64", "국민연금공단 영문 사이트", "nps.or.kr"),
        ("/publish/html/eng_site/eng_sub02_2.html", "p026_www_4insure_or_kr_publish_html_eng_site_eng_sub02_2_html:node-64", "국민건강보험공단 영문 사이트", "nhis.or.kr"),
        ("/publish/html/eng_site/eng_sub02_3.html", "p027_www_4insure_or_kr_publish_html_eng_site_eng_sub02_3_html:node-64", "고용노동부 영문 사이트", "moel.go.kr"),
        ("/publish/html/eng_site/eng_sub02_3.html", "p027_www_4insure_or_kr_publish_html_eng_site_eng_sub02_3_html:node-65", "고용보험 사이트 링크", "moel.go.kr"),
        ("/publish/html/eng_site/eng_sub02_4.html", "p028_www_4insure_or_kr_publish_html_eng_site_eng_sub02_4_html:node-64", "근로복지공단 사이트 링크", "moel.go.kr"),
        (eng_main, "p003_www_4insure_or_kr_publish_html_eng_site_eng_main_html:node-10", "영문 사이트맵 내부 이동", "eng_sitemap"),
    ]
    for i, (path, node, label, expected) in enumerate(external_cases, 1):
        steps = [wait("s1", node), capture("s2", node, "text", f"externalLabel{i}"), click("s3", node), expect_url("s4", expected)]
        add(scenario(f"4INSURE-EXTNAV-{i:03d}", label, f"{label} 클릭 시 예상 기관/사이트 경로로 이동하는지 확인한다.", "externalNavigation", "P2", ["@external", "@english"], {}, path, steps, "4insure externalNavigation. 영문 기관 소개 페이지의 외부 링크는 공공기관 연결 신뢰성이 중요하므로 링크 라벨 캡처 후 목적 도메인 단서를 검증한다."))

    compare_cases = [
        (home, H["company_login"], login_path, L["heading"], "homeLoginTitle", "홈에서 로그인 페이지 제목 변화"),
        (home, H["english"], eng_main, "p003_www_4insure_or_kr_publish_html_eng_site_eng_main_html:node-74", "homeEnglishTitle", "국문에서 영문 메인 제목 변화"),
        (home, H["sitemap"], sitemap_path, S["heading"], "homeSitemapTitle", "홈에서 사이트맵 제목 변화"),
        (login_path, L["heading"], login_path, L["cert_heading"], "loginHeading", "ID 로그인 제목과 인증서 로그인 제목 비교"),
        (sitemap_path, S["business_work"], sitemap_path, S["forms"], "businessWorkLabel", "업무 섹션과 자료실 라벨 구분"),
    ]
    for i, (path, node, _target_path, target_node, key, label) in enumerate(compare_cases, 1):
        steps = [capture("s1", node, "text", key)]
        if path != _target_path:
            steps.append(click("s2", node))
            steps.append(wait("s3", target_node))
            steps.append(expect_change("s4", target_node, key))
        else:
            steps.append(scroll_to("s2", target_node))
            steps.append(expect_change("s3", target_node, key))
        add(scenario(f"4INSURE-CAPTU-TEXT-{i:03d}", label, f"{label}을 capture 후 대상 영역의 텍스트가 이전 값과 구분되는지 확인한다.", "capture_compare", "P1", ["@capture", "@compare"], {}, path, steps, "4insure capture_compare. 단순 이동 확인을 넘어 이전 텍스트와 목적 영역 텍스트가 달라지는지 확인해 잘못된 동일 페이지 체류를 탐지한다."))

    artifact_cases = [
        (home, H["manual"], "homeScrollManual", "홈 하단 매뉴얼 영역 캡처"),
        (sitemap_path, S["error_helper"], "sitemapScrollHelp", "사이트맵 하단 오류해결도우미 캡처"),
        (login_path, L["cert_heading"], "loginScrollCert", "로그인 인증서 영역 캡처"),
        (eng_main, "p003_www_4insure_or_kr_publish_html_eng_site_eng_main_html:node-101", "engScrollFaq", "영문 FAQ 더보기 캡처"),
        ("/publish/html/eng_site/eng_sub05_1.html", "p031_www_4insure_or_kr_publish_html_eng_site_eng_sub05_1_html:node-42", "faqScreenshot", "영문 FAQ 제목 스크린샷 캡처"),
    ]
    for i, (path, node, key, label) in enumerate(artifact_cases, 1):
        kind = "screenshot" if "Screenshot" in key or "screenshot" in key.lower() else "visible"
        steps = [scroll("s1", "down", 1000), scroll_to("s2", node), capture("s3", node, kind, key), expect_visible("s4", node)]
        add(scenario(f"4INSURE-CAPTU-ARTI-{i:03d}", label, f"{label}를 통해 스크롤 후 주요 영역의 캡처/가시성 아티팩트를 확보한다.", "capture_compare", "P2", ["@capture", "@artifact"], {}, path, steps, "4insure capture_compare. 긴 공공기관 페이지는 하단 콘텐츠 누락이 잦으므로 스크롤 후 visible/screenshot capture로 렌더링 상태를 남긴다."))

    press_cases = [
        (home, H["search_input"], {"keyword": "보험료"}, "홈 검색 Enter 제출"),
        (login_path, L["search_input"], {"keyword": "공동인증서"}, "로그인 화면 검색 Enter 제출"),
        (login_path, L["id_input"], {"userId": "qa_company_001"}, "ID 입력 후 Tab 이동"),
        (login_path, L["pw_input"], {"password": "WrongPw!234"}, "비밀번호 입력 후 Enter 제출"),
        (home, H["chatbot"], {}, "챗봇 팝업 Escape 닫기 시도"),
    ]
    for i, (path, node, data, label) in enumerate(press_cases, 1):
        if "keyword" in data:
            steps = [fill("s1", node, "keyword"), press("s2", node, "Enter"), expect_visible("s3", node)]
        elif "userId" in data:
            steps = [fill("s1", node, "userId"), press("s2", node, "Tab"), expect_visible("s3", L["pw_input"])]
        elif "password" in data:
            steps = [fill("s1", node, "password"), press("s2", node, "Enter"), expect_visible("s3", L["login_button"])]
        else:
            steps = [click("s1", node, "domChangedOptional"), press("s2", node, "Escape"), expect_visible("s3", node)]
        add(scenario(f"4INSURE-PRESS-{i:03d}", label, f"{label} 키보드 상호작용이 마우스 클릭 없이도 안정적으로 처리되는지 확인한다.", "press_key", "P2", ["@keyboard", "@accessibility"], data, path, steps, "4insure press_key. 공공 서비스는 키보드 접근성이 중요하므로 Enter/Tab/Escape 흐름을 실제 입력 요소와 결합해 검증한다."))

    select_cases = [
        (home, H["footer_select"], "국민연금 관련사이트 선택", "nps"),
        (home, H["footer_select"], "건강보험 관련사이트 선택", "nhis"),
        (login_path, L["footer_select"], "로그인 화면 관련사이트 선택", "nps"),
        (sitemap_path, S["footer_select"], "사이트맵 관련사이트 선택", "nhis"),
    ]
    for i, (path, select_node, label, value) in enumerate(select_cases, 1):
        steps = [scroll_to("s1", select_node), select("s2", select_node, value), expect_visible("s3", select_node)]
        add(scenario(f"4INSURE-SELCHK-{i:03d}", label, f"{label} 후 관련기관 선택 UI가 유지되는지 확인한다.", "select_check", "P2", ["@select", "@footer"], {}, path, steps, "4insure select_check. footer 관련기관 select는 외부기관 이동 전 단계이므로 select 동작 자체와 UI 안정성을 검증한다."))


add_baseline_scenarios()
add_regression_scenarios()
add_e2e_scenarios()
add_auth_scenarios()
add_content_scenarios()
add_form_and_data_scenarios()
add_dynamic_external_capture_key_select_scenarios()

missing = []
for sc in scenarios:
    for step in sc["steps"]:
        target_refs = []
        if "targetRef" in step:
            target_refs.append(step["targetRef"])
        if "assertion" in step and "targetRef" in step["assertion"]:
            target_refs.append(step["assertion"]["targetRef"])
        for target in target_refs:
            if target["nodeId"] not in by_id:
                missing.append((sc["scenarioId"], step["stepId"], target["nodeId"]))
if missing:
    raise SystemExit("Missing node ids: " + repr(missing[:10]))

suite = {
    "suiteId": "4INSURE-2026-001",
    "title": "4대사회보험 정보연계센터 QA Scenario Suite",
    "description": "4insure 서비스의 공통 내비게이션, 인증 민감 업무, 민원 신고 보호 흐름, 영문 안내, 외부기관 이동, 검색/입력/동적 UI를 포함한 학습용 QA 시나리오 모음.",
    "analysisContext": {
        "analysisJobId": SITE["site"]["jobId"],
        "siteName": SITE["site"]["name"],
        "rootHost": SITE["site"]["rootHost"],
        "pageGroups": [{"group": g["group"], "count": g["count"]} for g in SITE["pageGroups"]],
    },
    "environment": {
        "baseURL": "https://www.4insure.or.kr/",
        "locale": "ko-KR",
        "viewport": {"width": 1920, "height": 1080},
    },
    "defaults": {
        "executionPolicy": {
            "stopOnFailure": False,
            "maxStepRetries": 1,
            "timeoutMs": 15000,
            "expectTimeoutMs": 5000,
            "captureOnFailure": True,
            "captureOnSuccess": False,
        },
        "safety": {
            "allowExternalNavigation": False,
            "allowFileUpload": False,
            "allowDestructiveAction": False,
            "allowSensitiveAuthAction": False,
        },
    },
    "scenarios": scenarios,
    "reasoning": "auto-built 4insure suite using service-risk based scenario design: public service navigation, auth-protected civil complaint flows, certificate/login security, sitemap discovery, English information pages, external agency links, forms, keyboard accessibility, dynamic UI, and capture comparisons.",
}

OUT.write_text(json.dumps(suite, ensure_ascii=False, indent=2), encoding="utf-8")

print(json.dumps({
    "output": str(OUT),
    "scenarioCount": len(scenarios),
    "categoryCounts": Counter(s["category"] for s in scenarios),
    "priorityCounts": Counter(s["priority"] for s in scenarios),
}, ensure_ascii=False, indent=2))
