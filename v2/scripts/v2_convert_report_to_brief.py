"""final-report.json → scenario-brief.json 변환기.

testInput/ 의 final-report-{site}.json 들을 brief schema 로 변환해
data/v2/briefs/{category}/{site}/p001_homepage/scenario-brief.json 으로 저장.

변환 규칙:
  - final-report.elements[] → brief.elements / actionCandidates / assertionTargets 로 분배
    · actionType 이 click/fill/select/check 등 → actionCandidates
    · assertable 한 (text 보유 + importance != none) → assertionTargets
    · 나머지 → elements
  - id → nodeId 리네임
  - locators / bbox 등 v2 학습 입력에 불필요한 메타 제거
  - reference-qa 에서 실제 사용된 nodeId 들은 importance 보강
  - autoScenarioEligible 휴리스틱 부여 (importance=high + actionable → True)

수동 검증/보강 필요:
  - assertionHints / scenarioHints 는 final-report 에 없음 → 비워둠 (모델이 inference)
  - purpose 도 비어 있을 수 있음 (category 로 추정)
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "testInput"
DST_BRIEFS = ROOT / "v2" / "data" / "briefs"

# 사이트 → 카테고리 매핑 (consolidate 와 동일)
SITE_CATEGORY = {
    "baemin": "booking", "daangn": "ecommerce", "dunamu": "finance-public",
    "kakao": "search-portal", "line": "sns-message", "moloco": "saas-b2b",
    "naver": "search-portal", "sendbird": "saas-b2b", "toss": "finance-public",
    "yanolja": "booking", "zigbang": "realestate-map",
}

# actionType → 분류
ACTION_TYPES = {
    "navigate", "click", "submit", "fill", "select", "check", "uncheck",
    "press", "open", "toggle", "expand",
}
# 텍스트 검증 가능한 element 분류
ASSERTABLE_CATEGORIES = {
    "heading", "title", "text", "label", "badge", "status", "alert",
}


def collect_used_node_ids(suite_path: Path) -> set[str]:
    """reference QA 에서 실제 사용된 nodeId 수집."""
    used: set[str] = set()
    if not suite_path.exists():
        return used
    suite = json.loads(suite_path.read_text(encoding="utf-8"))

    def walk(o: Any) -> None:
        if isinstance(o, dict):
            nid = o.get("nodeId")
            if isinstance(nid, str):
                used.add(nid)
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)

    walk(suite)
    return used


def slim_locator_text(elem: dict) -> str | None:
    """locators 에서 text 전략 hint 추출 (text 필드 없을 때 fallback)."""
    if elem.get("text"):
        return elem["text"]
    for loc in elem.get("locators") or []:
        if isinstance(loc, dict) and loc.get("strategy") == "text":
            v = loc.get("value")
            if isinstance(v, str):
                return v
    return None


def classify_element(elem: dict) -> str:
    """elem → 'action' | 'assertion' | 'element'."""
    action_type = elem.get("actionType")
    category = elem.get("category", "")
    if action_type in ACTION_TYPES:
        return "action"
    if category in ASSERTABLE_CATEGORIES and (elem.get("text") or slim_locator_text(elem)):
        return "assertion"
    return "element"


def derive_purpose(elem: dict) -> str:
    """category + actionType 으로 purpose 추정."""
    cat = elem.get("category", "")
    action = elem.get("actionType", "")
    if cat == "login":
        return "auth_entry"
    if cat == "search":
        return "search_input" if action in ("fill", "click") else "search_entry"
    if cat == "nav" and action == "navigate":
        return "navigate"
    if action == "submit":
        return "form_submit"
    if action in ("click", "navigate"):
        return f"{cat}_click" if cat else "click"
    if action == "fill":
        return f"{cat}_fill" if cat else "fill"
    return cat or "unknown"


def derive_action_hints(elem: dict) -> tuple[list[str], list[str]]:
    """category 로 scenarioHints / assertionHints 추정 (단순 휴리스틱)."""
    cat = elem.get("category", "")
    action = elem.get("actionType", "")
    sh: list[str] = []
    ah: list[str] = []
    if cat == "login":
        sh.append("auth_entry_flow")
        ah.extend(["url_changed", "auth_redirected"])
    elif cat == "search":
        if action == "fill":
            sh.append("search_input_flow")
        else:
            sh.append("search_submit_flow")
        ah.append("url_changed")
    elif action == "navigate":
        sh.append("page_navigation")
        ah.append("url_changed")
    elif action == "click":
        sh.append("cta_in_page")
        ah.append("visible_content_changed")
    return sh, ah


def convert_report_to_brief(report: dict, used_node_ids: set[str]) -> dict:
    page = report.get("page") or {}
    elements_in = report.get("elements") or []
    job_id = report.get("jobId")

    action_candidates = []
    assertion_targets = []
    elements_out = []

    for e in elements_in:
        if not isinstance(e, dict):
            continue
        nid = e.get("id")
        if not isinstance(nid, str):
            continue
        kind = classify_element(e)
        text = e.get("text") or slim_locator_text(e)
        importance = e.get("importance", "medium")
        # reference-qa 에서 실제 사용된 nodeId 는 high 로 승격
        if nid in used_node_ids and importance == "low":
            importance = "medium"

        base = {
            "nodeId": nid,
            "category": e.get("category"),
            "importance": importance,
        }
        if text:
            base["text"] = text
        if e.get("group"):
            base["group"] = e["group"]

        if kind == "action":
            scenario_hints, assertion_hints = derive_action_hints(e)
            cand = {
                **base,
                "purpose": derive_purpose(e),
                "interactionModel": (
                    "auth_required_action" if e.get("category") == "login"
                    else "direct_action"
                ),
                "scenarioHints": scenario_hints,
                "assertionHints": assertion_hints,
                "candidateConfidence": 0.7 if nid in used_node_ids else 0.4,
                "confidenceBasis": "category_actionType_heuristic",
                "autoScenarioEligible": (
                    nid in used_node_ids
                    or (importance == "high" and e.get("category") in {"search", "login", "nav"})
                ),
            }
            if e.get("href"):
                cand["targetUrl"] = e["href"]
            action_candidates.append(cand)
        elif kind == "assertion":
            assertion_targets.append({
                **base,
                "tag": e.get("tag"),
            })
        else:
            elements_out.append({
                **base,
                "purpose": derive_purpose(e),
            })

    return {
        "briefVersion": "2.1-converted-from-final-report",
        "jobId": job_id,
        "page": {
            "url": page.get("finalUrl") or page.get("url"),
            "title": page.get("title"),
            "hostname": page.get("hostname"),
            "normalizedPath": page.get("normalizedPath"),
        },
        "pageReadiness": {
            "requiresWaitBeforeAssertions": False,
            "introPresent": False,
            "recommendedWaitMs": None,
        },
        "actionCandidates": action_candidates,
        "assertionTargets": assertion_targets,
        "elements": elements_out,
        "_meta": {
            "sourcedFrom": "testInput/final-report-*.json",
            "convertedBy": "scratch/v2_convert_report_to_brief.py",
            "note": "scenarioHints/assertionHints 는 휴리스틱 추정. 학습 시 teacher 가 이를 무시하고 brief 의 다른 시그널로 시나리오 결정해도 무방.",
        },
    }


def main() -> int:
    if not SRC.exists():
        print(f"source missing: {SRC}", file=sys.stderr)
        return 1

    converted = []
    for rep_path in sorted(SRC.glob("final-report-*.json")):
        m = re.match(r"final-report-(.+)\.json$", rep_path.name)
        if not m:
            continue
        site = m.group(1)
        category = SITE_CATEGORY.get(site, "uncategorized")

        # reference QA 에서 사용된 nodeId 수집 (가능하면)
        ref_path = ROOT / "scratch" / f"reference-qa-{site}.json"
        used_nids = collect_used_node_ids(ref_path)

        report = json.loads(rep_path.read_text(encoding="utf-8"))
        brief = convert_report_to_brief(report, used_nids)

        out_dir = DST_BRIEFS / category / site / "p001_homepage"
        out_dir.mkdir(parents=True, exist_ok=True)
        out_path = out_dir / "scenario-brief.json"
        out_path.write_text(json.dumps(brief, ensure_ascii=False, indent=2),
                            encoding="utf-8")
        converted.append({
            "site": site, "category": category, "page_id": "p001_homepage",
            "actionCandidates": len(brief["actionCandidates"]),
            "assertionTargets": len(brief["assertionTargets"]),
            "elements": len(brief["elements"]),
            "used_node_ids_referenced": len(used_nids),
        })
        print(f"  {site:10s} ({category:20s}) → "
              f"AC={len(brief['actionCandidates']):2d} "
              f"AT={len(brief['assertionTargets']):2d} "
              f"E={len(brief['elements']):2d} "
              f"used_nids={len(used_nids)}")

    summary_path = ROOT / "v2" / "data" / "manifests" / "converted_briefs.json"
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.write_text(
        json.dumps({"version": 1, "converted": converted,
                    "total": len(converted)}, ensure_ascii=False, indent=2),
        encoding="utf-8")
    print(f"\nconverted {len(converted)} briefs → {DST_BRIEFS}")
    print(f"summary → {summary_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
