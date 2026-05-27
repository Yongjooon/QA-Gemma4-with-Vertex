"""v1 자산을 v2 seed 데이터로 통합.

v1 에서 만든 페이지 brief / reference QA / final-report 를 v2 디렉토리로
정리해 학습 시작점을 만든다. 새 LLM 호출 없음 — 순수 통합.

수집 대상:
  1. qa 분석/p001~p021/ — 21 gmarket 페이지 {brief, suite, final-report} 쌍
  2. scratch/reference-qa-*.json — 11 외부 사이트 reference QA (brief 없음)
  3. testInput/final-report-*.json — 11 외부 사이트 final-report (brief 와 schema 다름)
  4. data/processed/mind2web/ — 보조 데이터 (선택적)

산출:
  data/v2/seed/briefs/{site}/{page}/scenario-brief.json
  data/v2/seed/suites/{site}/{page}/reference-qa.json
  data/v2/seed/references/{site}/final-report.json
  data/v2/manifests/seed_inventory.json
  data/v2/manifests/sites.json
  data/v2/manifests/briefs.json
"""
from __future__ import annotations

import json
import re
import shutil
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]   # v2/scripts/x.py → project root
SRC_GMARKET = ROOT / "qa 분석"
SRC_REFERENCES = ROOT / "scratch"
SRC_TESTINPUT = ROOT / "testInput"
SRC_MIND2WEB = ROOT / "data" / "processed" / "mind2web"

DST = ROOT / "v2" / "data"
DST_SEED_BRIEFS = DST / "seed" / "briefs"
DST_SEED_SUITES = DST / "seed" / "suites"
DST_SEED_REFS = DST / "seed" / "references"
DST_MANIFESTS = DST / "manifests"

# 사이트 카테고리 매핑 (v2학습계획.md §3.1)
SITE_CATEGORY = {
    "gmarket": "ecommerce",
    "baemin": "booking",          # 배달 — 예약/티켓 인접
    "daangn": "ecommerce",         # 당근마켓 (C2C 이커머스)
    "dunamu": "finance-public",
    "kakao": "search-portal",
    "line": "sns-message",
    "moloco": "saas-b2b",
    "naver": "search-portal",
    "sendbird": "saas-b2b",
    "toss": "finance-public",
    "yanolja": "booking",
    "zigbang": "realestate-map",
}


def safe_name(s: str) -> str:
    """파일명 안전화."""
    s = re.sub(r"[^\w\-]+", "_", s)
    return s.strip("_") or "_"


def iter_gmarket_pages():
    """qa 분석/ 의 21 gmarket 페이지 디렉토리 yield."""
    if not SRC_GMARKET.exists():
        return
    for child in sorted(SRC_GMARKET.iterdir()):
        if not child.is_dir():
            continue
        if not child.name.startswith("p"):
            continue
        yield child


def iter_external_references():
    """scratch/reference-qa-*.json 의 외부 11 사이트."""
    if not SRC_REFERENCES.exists():
        return
    for f in sorted(SRC_REFERENCES.glob("reference-qa-*.json")):
        m = re.match(r"reference-qa-(.+)\.json$", f.name)
        if m:
            yield m.group(1), f


def iter_testinput_reports():
    """testInput/final-report-*.json 의 외부 11 사이트."""
    if not SRC_TESTINPUT.exists():
        return
    for f in sorted(SRC_TESTINPUT.glob("final-report-*.json")):
        m = re.match(r"final-report-(.+)\.json$", f.name)
        if m:
            yield m.group(1), f


def consolidate_gmarket(stats: Counter, manifest: list[dict]) -> int:
    """21 gmarket 페이지 → seed/briefs + seed/suites."""
    site = "gmarket"
    site_dst_brief = DST_SEED_BRIEFS / "ecommerce" / site
    site_dst_suite = DST_SEED_SUITES / "ecommerce" / site
    site_dst_brief.mkdir(parents=True, exist_ok=True)
    site_dst_suite.mkdir(parents=True, exist_ok=True)

    n = 0
    for page_dir in iter_gmarket_pages():
        page_id = page_dir.name           # e.g. p001_www_gmarket_co_kr_
        brief_src = page_dir / "scenario-brief.json"
        suite_src = page_dir / "reference-qa.json"
        report_src = page_dir / "final-report.json"

        if not brief_src.exists():
            stats["missing_brief"] += 1
            continue

        # brief 복사
        page_dst_brief = site_dst_brief / page_id
        page_dst_brief.mkdir(parents=True, exist_ok=True)
        shutil.copy2(brief_src, page_dst_brief / "scenario-brief.json")

        # suite (reference-qa) 가 있으면 복사
        suite_present = suite_src.exists()
        if suite_present:
            page_dst_suite = site_dst_suite / page_id
            page_dst_suite.mkdir(parents=True, exist_ok=True)
            shutil.copy2(suite_src, page_dst_suite / "reference-qa.json")
            stats["gmarket_with_suite"] += 1

        # final-report 가 있으면 references 로 복사
        if report_src.exists():
            page_dst_ref = DST_SEED_REFS / "ecommerce" / site / page_id
            page_dst_ref.mkdir(parents=True, exist_ok=True)
            shutil.copy2(report_src, page_dst_ref / "final-report.json")

        # brief 메타 추출
        try:
            brief = json.loads(brief_src.read_text(encoding="utf-8"))
            page_meta = brief.get("page") or {}
        except Exception:
            page_meta = {}

        manifest.append({
            "site": site,
            "category": "ecommerce",
            "page_id": page_id,
            "url": page_meta.get("url"),
            "title": page_meta.get("title"),
            "hostname": page_meta.get("hostname"),
            "has_brief": True,
            "has_suite": suite_present,
            "has_final_report": report_src.exists(),
            "source": "qa 분석/",
        })
        stats["gmarket_pages"] += 1
        n += 1
    return n


def consolidate_external_references(stats: Counter, manifest: list[dict]) -> int:
    """11 외부 사이트 reference QA + final-report → seed/suites + seed/references.

    이쪽은 brief 가 없음. final-report 는 brief 와 schema 다름.
    학습용으로 직접 못 쓰지만 reference QA 의 nodeId 매핑은 final-report 와 동일하므로
    "brief 없는 (suite, report) 쌍" 으로 보존 → 향후 brief 변환 시 사용.
    """
    # final-report 를 site -> path 로 매핑
    reports = {site: path for site, path in iter_testinput_reports()}

    n = 0
    for site, ref_path in iter_external_references():
        category = SITE_CATEGORY.get(site, "uncategorized")
        site_dst_suite = DST_SEED_SUITES / category / site / "homepage"
        site_dst_suite.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ref_path, site_dst_suite / "reference-qa.json")

        report_present = site in reports
        if report_present:
            site_dst_ref = DST_SEED_REFS / category / site
            site_dst_ref.mkdir(parents=True, exist_ok=True)
            shutil.copy2(reports[site], site_dst_ref / "final-report.json")

        # final-report 에서 page 메타 추출
        page_meta = {}
        if report_present:
            try:
                rep = json.loads(reports[site].read_text(encoding="utf-8"))
                page_meta = rep.get("page") or {}
            except Exception:
                pass

        manifest.append({
            "site": site,
            "category": category,
            "page_id": "homepage",
            "url": page_meta.get("finalUrl") or page_meta.get("url"),
            "title": page_meta.get("title"),
            "hostname": page_meta.get("hostname"),
            "has_brief": False,                    # ★ brief 없음 → 차후 변환 필요
            "has_suite": True,
            "has_final_report": report_present,
            "source": "scratch/reference-qa + testInput/",
            "needs_brief_conversion": True,
        })
        stats["external_pages"] += 1
        n += 1
    return n


def write_manifests(manifest: list[dict], stats: Counter) -> None:
    DST_MANIFESTS.mkdir(parents=True, exist_ok=True)

    # briefs.json — 페이지 단위 인벤토리
    (DST_MANIFESTS / "briefs.json").write_text(
        json.dumps({"version": 1, "pages": manifest}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    # sites.json — 사이트 단위 집계
    sites_agg: dict[str, dict] = defaultdict(lambda: {
        "category": None, "page_count": 0,
        "with_brief": 0, "with_suite": 0, "with_final_report": 0,
        "needs_brief_conversion": 0, "pages": [],
    })
    for m in manifest:
        s = sites_agg[m["site"]]
        s["category"] = m["category"]
        s["page_count"] += 1
        if m["has_brief"]:
            s["with_brief"] += 1
        if m["has_suite"]:
            s["with_suite"] += 1
        if m["has_final_report"]:
            s["with_final_report"] += 1
        if m.get("needs_brief_conversion"):
            s["needs_brief_conversion"] += 1
        s["pages"].append(m["page_id"])

    sites_payload = {
        "version": 1,
        "category_distribution": Counter(s["category"] for s in sites_agg.values()),
        "site_count": len(sites_agg),
        "sites": {k: v for k, v in sorted(sites_agg.items())},
    }
    sites_payload["category_distribution"] = dict(sites_payload["category_distribution"])
    (DST_MANIFESTS / "sites.json").write_text(
        json.dumps(sites_payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    # seed_inventory.json — 통합 통계 + 다음 작업 표시
    inv = {
        "version": 1,
        "stats": dict(stats),
        "totals": {
            "site_count": len(sites_agg),
            "page_count": len(manifest),
            "pages_with_brief": sum(1 for m in manifest if m["has_brief"]),
            "pages_with_suite": sum(1 for m in manifest if m["has_suite"]),
            "pages_needing_brief_conversion": sum(
                1 for m in manifest if m.get("needs_brief_conversion")
            ),
        },
        "category_breakdown": dict(Counter(m["category"] for m in manifest)),
        "v2_target_recap": {
            "target_sites": 70,
            "target_pages": 500,
            "current_sites": len(sites_agg),
            "current_pages": len(manifest),
            "site_gap": max(0, 70 - len(sites_agg)),
            "page_gap": max(0, 500 - len(manifest)),
        },
    }
    (DST_MANIFESTS / "seed_inventory.json").write_text(
        json.dumps(inv, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def link_mind2web_optional() -> None:
    """data/processed/mind2web 가 있으면 manifest 에 링크만 (복사 X — 큼)."""
    if not SRC_MIND2WEB.exists():
        return
    DST_MANIFESTS.mkdir(parents=True, exist_ok=True)
    info = {
        "source_path": str(SRC_MIND2WEB.relative_to(ROOT)),
        "purpose": "v2 메인 데이터 아님 — 보조 warm-up 1 epoch 옵션 / 또는 폐기",
        "note": "v2학습계획.md §1 약점 분석에서 Mind2Web 전이 약함 결론. 권장: 폐기.",
        "files": [str(p.relative_to(ROOT)) for p in sorted(SRC_MIND2WEB.glob("*.jsonl"))],
    }
    (DST_MANIFESTS / "mind2web_link.json").write_text(
        json.dumps(info, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def main() -> int:
    print(f"[v2] consolidating existing v1 assets → {DST}", flush=True)
    DST_SEED_BRIEFS.mkdir(parents=True, exist_ok=True)
    DST_SEED_SUITES.mkdir(parents=True, exist_ok=True)
    DST_SEED_REFS.mkdir(parents=True, exist_ok=True)

    stats: Counter = Counter()
    manifest: list[dict] = []

    n1 = consolidate_gmarket(stats, manifest)
    print(f"  gmarket pages consolidated: {n1}")
    n2 = consolidate_external_references(stats, manifest)
    print(f"  external sites consolidated: {n2}")

    write_manifests(manifest, stats)
    link_mind2web_optional()

    print(f"  manifests written → {DST_MANIFESTS}")
    print(f"  total pages in seed: {len(manifest)}")
    print(f"  pages with brief: {sum(1 for m in manifest if m['has_brief'])}")
    print(f"  pages needing brief conversion: "
          f"{sum(1 for m in manifest if m.get('needs_brief_conversion'))}")
    print(f"  v2 target gap: sites {max(0, 70 - len({m['site'] for m in manifest}))}, "
          f"pages {max(0, 500 - len(manifest))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
