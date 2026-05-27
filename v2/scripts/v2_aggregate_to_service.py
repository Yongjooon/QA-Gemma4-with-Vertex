"""페이지 단위 brief → 서비스 단위 (analysis-summary + site-summary) 합성.

입력:  v2/data/web/{site}/pages/{page_id}/scenario-brief.json (있는 경우 final-report.json도)
출력:  v2/data/services/{site}/analysis-summary.json
       v2/data/services/{site}/site-summary.json
       v2/data/manifests/services_inventory.json

서비스 1개당 학습 단위 1개. analysis-summary 의 pageBriefs[] 는
(qualifiedNodeId 부착된) 모든 페이지 brief 의 actionCandidates / assertionTargets / elements 를 담는다.

site-summary 는 페이지 brief 들의 패턴을 자동 추출:
  - functionalPatterns: 카테고리/purpose/scenarioHints 그룹핑
  - scenarioClusters: assertionHints 기반 cluster 분류
  - assertionVocabulary: 페이지 전반에 등장한 assertionHints 합집합
  - executionNotes: 보조 메타
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
WEB_DIR = ROOT / "v2" / "data" / "web"
SERVICES_DIR = ROOT / "v2" / "data" / "services"
MANIFEST_DIR = ROOT / "v2" / "data" / "manifests"

# ─────────── 패턴 분류 룰 ───────────
# (category, purpose) → patternId / type / subtype 매핑
PATTERN_RULES: list[tuple[dict, dict]] = [
    # rule = (match dict, pattern meta dict)
    ({"category": "search"},
     {"patternId": "search", "type": "form", "subtype": "search_flow",
      "description": "Search input + submit pattern that produces a result page.",
      "scenarioHints": ["search_flow"], "assertionHints": ["url_changed", "visible_content_changed"],
      "recommendedTestTypes": ["smoke", "e2e"]}),
    ({"category": "login"},
     {"patternId": "auth-entry", "type": "auth", "subtype": "auth_entry",
      "description": "Login / signup / logout entry points.",
      "scenarioHints": ["auth_entry_flow"], "assertionHints": ["auth_redirected", "url_changed"],
      "recommendedTestTypes": ["smoke", "authSensitive"], "requiresAuth": True}),
    ({"purpose": "primary_cta"},
     {"patternId": "primary-cta", "type": "cta", "subtype": "primary_cta",
      "description": "Hero / primary CTA buttons that drive the page's main intent.",
      "scenarioHints": ["hero_banner_interaction"], "assertionHints": ["visible_content_changed", "url_changed"],
      "recommendedTestTypes": ["smoke", "regression"]}),
    ({"category": "tab"},
     {"patternId": "tabs-and-accordions", "type": "deferred_dynamic",
      "subtype": "deferred_tab_or_accordion",
      "description": "Tab and accordion toggles. Validation of revealed content is deferred.",
      "scenarioHints": ["interaction_state_change"],
      "assertionHints": ["tab_content_changed", "region_expanded"],
      "recommendedTestTypes": ["regression", "deferredDynamic"], "requiresDeferredInteraction": True}),
    ({"category": "nav", "purpose": "global_nav"},
     {"patternId": "global-navigation", "type": "navigation",
      "subtype": "internal_section_navigation",
      "description": "Top-level header navigation entries that route to major site sections.",
      "scenarioHints": ["header_navigation"],
      "assertionHints": ["url_changed", "page_title_changed"],
      "recommendedTestTypes": ["smoke", "regression"]}),
    ({"purpose": "global_nav"},
     {"patternId": "global-navigation", "type": "navigation",
      "subtype": "internal_section_navigation",
      "description": "Top-level header navigation entries that route to major site sections.",
      "scenarioHints": ["header_navigation"],
      "assertionHints": ["url_changed", "page_title_changed"],
      "recommendedTestTypes": ["smoke", "regression"]}),
    ({"purpose": "external_link"},
     {"patternId": "external-links", "type": "navigation", "subtype": "external_partner_link",
      "description": "Links that leave the analyzed host (partner / subsidiary sites).",
      "scenarioHints": ["external_navigation"], "assertionHints": ["url_changed"],
      "recommendedTestTypes": ["regression", "externalNavigation"]}),
    ({"purpose": "detail_link"},
     {"patternId": "detail-entry", "type": "navigation", "subtype": "content_detail_link",
      "description": "Static links that lead from a listing/section into a content detail page.",
      "scenarioHints": ["content_discovery"], "assertionHints": ["url_changed"],
      "recommendedTestTypes": ["regression", "contentDiscovery"]}),
]

CLUSTER_BY_PATTERN_TYPE = {
    "form": ["e2e"],
    "auth": ["authSensitive"],
    "cta": ["smoke", "regression"],
    "deferred_dynamic": ["regression", "deferredDynamic"],
    "navigation": {  # subtype 별 분기
        "internal_section_navigation": ["smoke", "regression"],
        "external_partner_link": ["regression", "externalNavigation"],
        "content_detail_link": ["regression", "contentDiscovery"],
    },
}


# ─────────── 유틸 ───────────
def safe_qualify(nid: str | None, page_safe_name: str) -> str | None:
    if not nid:
        return None
    if ":" in nid:
        return nid
    return f"{page_safe_name}:{nid}"


def slim_candidate(c: dict, page_safe_name: str, kind: str = "action") -> dict:
    """actionCandidates / assertionTargets / elements 를 학습 입력용으로 매우 슬림.

    학습용 최소 정보만 유지:
      nodeId(qualifiedNodeId 형식), category, purpose, importance,
      text(50자 cap), targetUrl(외부 링크용), scenarioHints, assertionHints,
      autoScenarioEligible (T/F).
    제외:  candidateConfidence, confidenceBasis, reviewNeeded, exclusionReason,
           interactionModel, sourceNodeId, qualifiedNodeId(중복), group(대부분 nav/main)
    """
    qid = safe_qualify(c.get("nodeId"), page_safe_name)
    out = {"nodeId": qid}
    for k in ("category", "purpose", "importance"):
        v = c.get(k)
        if v not in (None, ""):
            out[k] = v
    txt = c.get("text")
    if isinstance(txt, str) and txt:
        out["text"] = txt if len(txt) <= 50 else txt[:47] + "..."
    if c.get("targetUrl"):
        out["targetUrl"] = c["targetUrl"]
    sh = c.get("scenarioHints")
    if isinstance(sh, list) and sh:
        out["scenarioHints"] = sh
    ah = c.get("assertionHints")
    if isinstance(ah, list) and ah:
        out["assertionHints"] = ah
    if c.get("autoScenarioEligible") is True:
        out["autoScenarioEligible"] = True
    if kind == "assertion" and c.get("tag"):
        out["tag"] = c["tag"]
    return out


# 페이지당 후보 수 cap (입력 토큰 절감)
MAX_ACTION_CANDIDATES_PER_PAGE = 30
MAX_ASSERTION_TARGETS_PER_PAGE = 15
MAX_ELEMENTS_PER_PAGE = 20


def _trim_by_importance(items: list[dict], cap: int) -> list[dict]:
    """importance high > medium > low > 그 외 순으로 정렬 후 cap 만큼만 유지."""
    if len(items) <= cap:
        return items
    rank = {"high": 0, "medium": 1, "low": 2}
    sorted_items = sorted(items, key=lambda x: rank.get(x.get("importance"), 3))
    return sorted_items[:cap]


def match_rule(c: dict, rule_match: dict) -> bool:
    return all(c.get(k) == v for k, v in rule_match.items())


# ─────────── 페이지 → 서비스 합성 ───────────
def build_page_brief_entry(brief: dict, page_safe_name: str) -> dict:
    """v2/data/web/{site}/pages/{p}/scenario-brief.json → analysis-summary.pageBriefs[i]"""
    page = brief.get("page") or {}
    ac = [slim_candidate(c, page_safe_name, "action")
          for c in (brief.get("actionCandidates") or []) if isinstance(c, dict)]
    at = [slim_candidate(c, page_safe_name, "assertion")
          for c in (brief.get("assertionTargets") or []) if isinstance(c, dict)]
    el = [slim_candidate(c, page_safe_name, "element")
          for c in (brief.get("elements") or []) if isinstance(c, dict)]
    return {
        "artifactSafeName": page_safe_name,
        "url": page.get("url"),
        "normalizedPath": page.get("normalizedPath"),
        "title": page.get("title"),
        "actionCandidates": _trim_by_importance(ac, MAX_ACTION_CANDIDATES_PER_PAGE),
        "assertionTargets": _trim_by_importance(at, MAX_ASSERTION_TARGETS_PER_PAGE),
        "elements": _trim_by_importance(el, MAX_ELEMENTS_PER_PAGE),
    }


def extract_patterns(page_briefs: list[dict]) -> tuple[list[dict], dict[str, list[str]], list[str]]:
    """페이지 brief 들에서 functionalPatterns + scenarioClusters + assertionVocabulary 추출."""
    pattern_buckets: dict[str, dict[str, Any]] = {}
    asn_vocab: set[str] = set()

    for pb in page_briefs:
        page_path = pb.get("normalizedPath") or pb.get("url") or pb.get("artifactSafeName")
        for kind_key in ("actionCandidates", "assertionTargets", "elements"):
            for c in pb.get(kind_key) or []:
                if not isinstance(c, dict):
                    continue
                # assertionHints 어휘 수집
                for h in c.get("assertionHints") or []:
                    if isinstance(h, str):
                        asn_vocab.add(h)

                # 첫 매칭 룰 적용
                for rule_match, rule_meta in PATTERN_RULES:
                    if match_rule(c, rule_match):
                        pid = rule_meta["patternId"]
                        bucket = pattern_buckets.setdefault(pid, {
                            **rule_meta,
                            "observedCount": 0,
                            "observedPaths": set(),
                            "examples": [],
                            "exampleSelectionReason": "clear_text_match",
                        })
                        bucket["observedCount"] += 1
                        if page_path:
                            bucket["observedPaths"].add(page_path)
                        text = c.get("text")
                        if isinstance(text, str) and text and len(bucket["examples"]) < 5:
                            bucket["examples"].append(text)
                        break

    # 정리: observedPaths set → list, recommendedScenarioCount/Priority 부여
    patterns: list[dict] = []
    clusters: dict[str, list[str]] = {
        "smoke": [], "regression": [], "e2e": [], "deferredDynamic": [],
        "authSensitive": [], "externalNavigation": [], "contentDiscovery": [],
    }
    for pid, b in pattern_buckets.items():
        b["observedPaths"] = sorted(b.pop("observedPaths"))
        b["observedPageCount"] = len(b["observedPaths"])
        b["representativePaths"] = b["observedPaths"][:3]
        # 시나리오 분류
        ptype = b.get("type")
        psub = b.get("subtype")
        # 매핑
        cluster_target = CLUSTER_BY_PATTERN_TYPE.get(ptype, [])
        if isinstance(cluster_target, dict):
            cluster_target = cluster_target.get(psub, [])
        for c in cluster_target:
            if pid not in clusters[c]:
                clusters[c].append(pid)
        # smoke 는 별도로 high-confidence + low-complexity 패턴만
        if pid in ("primary-cta", "auth-entry", "search") and pid not in clusters["smoke"]:
            clusters["smoke"].append(pid)
        # 권장 시나리오 수: observedCount 비례
        b["recommendedScenarioCount"] = max(1, min(5, b["observedCount"] // 5))
        b["scenarioPriority"] = "high" if pid in ("search", "primary-cta", "auth-entry") else "medium"
        b["executionComplexity"] = "moderate" if ptype in ("form", "auth", "deferred_dynamic") else "simple"
        patterns.append(b)

    return patterns, clusters, sorted(asn_vocab)


def build_site_summary(site: str, page_briefs: list[dict], job_id: str) -> dict:
    patterns, clusters, vocab = extract_patterns(page_briefs)

    # rootHost 추정
    root_host = ""
    root_url = ""
    for pb in page_briefs:
        url = pb.get("url") or ""
        m = re.match(r"https?://([^/]+)", url)
        if m:
            root_host = m.group(1)
            root_url = f"https://{root_host}/"
            break

    # pageGroups: normalizedPath 의 첫 segment 로 그룹핑
    groups: dict[str, list[str]] = defaultdict(list)
    for pb in page_briefs:
        path = pb.get("normalizedPath") or "/"
        if path == "/" or path == "":
            grp = "home"
        else:
            seg = path.strip("/").split("/")[0]
            grp = seg or "misc"
        if path not in groups[grp]:
            groups[grp].append(path)
    page_groups = [{"group": g, "count": len(p), "examples": p[:3]} for g, p in sorted(groups.items())]

    return {
        "summaryVersion": "1.2-aggregated",
        "site": {
            "name": site.upper(),
            "rootHost": root_host,
            "rootUrl": root_url,
            "jobId": job_id,
            "analyzedPageCount": len(page_briefs),
            "briefedPageCount": len(page_briefs),
        },
        "pageGroups": page_groups,
        "functionalPatterns": patterns,
        "assertionVocabulary": vocab,
        "scenarioClusters": clusters,
        "executionNotes": {
            "introOverlayPresent": False,
            "authSensitivePatterns": [p["patternId"] for p in patterns if p.get("requiresAuth")],
            "deferredDynamicPatternCount": sum(1 for p in patterns if p.get("requiresDeferredInteraction")),
            "deferredDynamicPatterns": [p["patternId"] for p in patterns if p.get("requiresDeferredInteraction")],
            "externalNavigationPatternCount": sum(1 for p in patterns if p.get("subtype") == "external_partner_link"),
        },
        "notes": [
            f"Aggregated from {len(page_briefs)} page briefs.",
        ],
    }


def build_analysis_summary(site: str, page_briefs: list[dict], job_id: str) -> dict:
    return {
        "schemaVersion": "1.0",
        "artifactType": "site-analysis-summary",
        "producer": "v2_aggregate_to_service.py",
        "jobId": job_id,
        "generatedAt": datetime.now(tz=timezone.utc).isoformat(),
        "site": {
            "rootUrl": (page_briefs[0].get("url") if page_briefs else "").rsplit("/", 1)[0] + "/" if page_briefs else "",
        },
        "pageSummaryCount": len(page_briefs),
        "pageBriefCount": len(page_briefs),
        "pageBriefs": page_briefs,
    }


# ─────────── 메인 ───────────
def aggregate_one_site(site: str, site_dir: Path) -> dict | None:
    pages_dir = site_dir / "pages"
    if not pages_dir.exists():
        return None

    page_briefs: list[dict] = []
    for page_dir in sorted(pages_dir.iterdir()):
        if not page_dir.is_dir():
            continue
        brief_path = page_dir / "scenario-brief.json"
        if not brief_path.exists():
            continue
        try:
            brief = json.loads(brief_path.read_text(encoding="utf-8"))
        except Exception:
            continue
        page_briefs.append(build_page_brief_entry(brief, page_dir.name))

    if not page_briefs:
        return None

    job_id = (page_briefs[0].get("url") or site) + ":" + datetime.now(tz=timezone.utc).strftime("%Y%m%d%H%M%S")

    analysis_summary = build_analysis_summary(site, page_briefs, job_id)
    site_summary = build_site_summary(site, page_briefs, job_id)

    out_dir = SERVICES_DIR / site
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "analysis-summary.json").write_text(
        json.dumps(analysis_summary, ensure_ascii=False, indent=2), encoding="utf-8")
    (out_dir / "site-summary.json").write_text(
        json.dumps(site_summary, ensure_ascii=False, indent=2), encoding="utf-8")

    # 사이트 통계 반환
    total_node_ids = sum(len(pb.get("actionCandidates", [])) +
                          len(pb.get("assertionTargets", [])) +
                          len(pb.get("elements", []))
                          for pb in page_briefs)
    return {
        "site": site,
        "page_count": len(page_briefs),
        "node_count": total_node_ids,
        "pattern_count": len(site_summary["functionalPatterns"]),
        "cluster_summary": {k: len(v) for k, v in site_summary["scenarioClusters"].items()},
    }


def main() -> int:
    if not WEB_DIR.exists():
        print(f"missing {WEB_DIR}", file=sys.stderr)
        return 1

    inventory = []
    for site_dir in sorted(WEB_DIR.iterdir()):
        if not site_dir.is_dir():
            continue
        result = aggregate_one_site(site_dir.name, site_dir)
        if result:
            inventory.append(result)
            print(f"  {result['site']:18s} pages={result['page_count']:>3d}  "
                  f"nodes={result['node_count']:>4d}  patterns={result['pattern_count']:>2d}")

    MANIFEST_DIR.mkdir(parents=True, exist_ok=True)
    inv_path = MANIFEST_DIR / "services_inventory.json"
    inv_path.write_text(json.dumps({
        "version": 1,
        "service_count": len(inventory),
        "total_pages": sum(s["page_count"] for s in inventory),
        "total_nodes": sum(s["node_count"] for s in inventory),
        "services": inventory,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n총 {len(inventory)} 서비스 합성 완료 → {SERVICES_DIR}")
    print(f"인벤토리 → {inv_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
