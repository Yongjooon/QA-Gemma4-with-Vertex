"""v2/data/web/ 에 수집된 brief 를 인벤토리화 + validator 로 sanity check.

산출:
  v2/data/manifests/web_inventory.json
  v2/data/manifests/web_brief_validation.json
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WEB_DIR = ROOT / "v2" / "data" / "web"
MANIFEST_DIR = ROOT / "v2" / "data" / "manifests"

sys.path.insert(0, str(Path(__file__).parent))
from v2_validate_suite import collect_valid_node_ids  # noqa: E402

# 사이트 → 카테고리 매핑 (v2/docs/사이트목록.md 와 동기화)
SITE_CATEGORY = {
    "11st": "ecommerce", "musinsa": "ecommerce", "ssg": "ecommerce",
    "naver": "search-portal", "daum": "search-portal", "google": "search-portal",
    "news_naver": "news-content", "daum_news": "news-content",
    "kakao_story": "sns-message", "instagram": "sns-message", "band": "sns-message",
    "kakaobank": "finance-public", "kbstarBank": "finance-public",
    "sinhanBank": "finance-public", "hometax": "finance-public",
    "wooribank": "finance-public", "hana": "finance-public",
    "interpark": "booking", "cgv": "booking", "koreanair": "booking",
    "megabox": "booking", "lottecinema": "booking",
    "ticket_melon": "booking", "yes24_ticket": "booking", "melon_ticket": "booking",
    "notion": "saas-b2b", "jandi": "saas-b2b", "linear": "saas-b2b",
    "slack": "saas-b2b", "figma": "saas-b2b",
    "youtube": "ott-media", "netflix": "ott-media",
    "tving": "ott-media", "watcha": "ott-media",
    "dabang": "realestate-map", "land_naver": "realestate-map", "map_naver": "realestate-map",
    "myrealtrip": "travel",
    "inflean": "education", "fastcampus": "education",
    "oliveyoung": "health-beauty", "hwahae": "health-beauty",
    "brunch": "creators-blog", "tistory": "creators-blog",
    # 2차 추가 (다양성 보강)
    "wikipedia": "wiki-docs", "namu_wiki": "wiki-docs", "en_wiki": "wiki-docs",
    "theqoo": "community", "clien": "community", "inven": "community",
    "steam": "gaming",
    "github": "dev-tools",
    "goodoc": "healthcare",
    "socar": "mobility",
    "upbit": "finance-public", "epeople": "gov-civic", "data": "gov-civic",
    "apple": "ecommerce", "yogiyo": "booking",
}


def main() -> int:
    if not WEB_DIR.exists():
        print(f"missing: {WEB_DIR}", file=sys.stderr)
        return 1

    pages: list[dict] = []
    by_site: Counter[str] = Counter()
    by_cat: Counter[str] = Counter()
    schema_versions: Counter[str] = Counter()
    node_id_distribution: list[int] = []
    issues: list[str] = []

    for site_dir in sorted(WEB_DIR.iterdir()):
        if not site_dir.is_dir():
            continue
        site = site_dir.name
        category = SITE_CATEGORY.get(site, "uncategorized")
        if category == "uncategorized":
            issues.append(f"site '{site}' has no category mapping")

        pages_dir = site_dir / "pages"
        if not pages_dir.exists():
            issues.append(f"{site}: no pages/ directory")
            continue

        for page_dir in sorted(pages_dir.iterdir()):
            if not page_dir.is_dir():
                continue
            brief_path = page_dir / "scenario-brief.json"
            if not brief_path.exists():
                issues.append(f"{site}/{page_dir.name}: missing scenario-brief.json")
                continue
            try:
                brief = json.loads(brief_path.read_text(encoding="utf-8"))
            except Exception as e:
                issues.append(f"{site}/{page_dir.name}: parse error {e}")
                continue

            schema_versions[str(brief.get("briefVersion", "unknown"))] += 1
            node_ids = collect_valid_node_ids(brief)
            page_meta = brief.get("page") or {}

            pages.append({
                "site": site,
                "category": category,
                "page_id": page_dir.name,
                "url": page_meta.get("url"),
                "title": page_meta.get("title"),
                "brief_path": str(brief_path.relative_to(ROOT)).replace("\\", "/"),
                "node_id_count": len(node_ids),
                "action_candidates": len(brief.get("actionCandidates") or []),
                "assertion_targets": len(brief.get("assertionTargets") or []),
                "elements": len(brief.get("elements") or []),
            })
            by_site[site] += 1
            by_cat[category] += 1
            node_id_distribution.append(len(node_ids))

    # 사이트별 분포 분석
    underweight = [s for s, n in by_site.items() if n < 3]
    rich = [s for s, n in by_site.items() if n >= 10]

    inventory = {
        "version": 1,
        "totals": {
            "sites": len(by_site),
            "pages": len(pages),
            "avg_pages_per_site": round(len(pages) / max(1, len(by_site)), 2),
            "median_node_ids_per_brief": (
                sorted(node_id_distribution)[len(node_id_distribution) // 2]
                if node_id_distribution else 0
            ),
        },
        "by_category": dict(by_cat),
        "by_site": dict(sorted(by_site.items())),
        "schema_versions": dict(schema_versions),
        "underweight_sites": sorted(underweight),  # 페이지 < 3
        "rich_sites": sorted(rich),                # 페이지 ≥ 10
        "issues": issues,
        "notes": [
            "underweight_sites = 페이지 분석이 1~2 개에 그친 사이트. "
            "v2 SFT 단계에서 사이트당 archetype 다양성 부족 위험 — 추가 분석 권장.",
            "rich_sites = 충분한 archetype 커버리지 가능.",
        ],
    }

    MANIFEST_DIR.mkdir(parents=True, exist_ok=True)
    (MANIFEST_DIR / "web_inventory.json").write_text(
        json.dumps(inventory, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    # 페이지 단위 manifest (전체 list)
    (MANIFEST_DIR / "web_pages.json").write_text(
        json.dumps({"version": 1, "pages": pages}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print(f"sites: {inventory['totals']['sites']}")
    print(f"pages: {inventory['totals']['pages']}")
    print(f"avg pages/site: {inventory['totals']['avg_pages_per_site']}")
    print(f"underweight (<3 pages): {len(underweight)} → {sorted(underweight)}")
    print(f"rich (≥10 pages):       {len(rich)}")
    print(f"category distribution: {dict(by_cat)}")
    if issues:
        print(f"issues: {len(issues)}")
        for i in issues[:5]:
            print(f"  - {i}")
    print(f"\nwritten:")
    print(f"  {MANIFEST_DIR / 'web_inventory.json'}")
    print(f"  {MANIFEST_DIR / 'web_pages.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
