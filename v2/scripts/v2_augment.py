"""서비스 단위 입력에 대한 6 augmentation 기법 적용 → teacher_inputs 생성.

기법 (v2학습계획.md §6.2):
  A. 페이지 subsetting        — 1 / 5 / 12 / all 페이지 무작위 선택
  B. archetype mix 강조       — smoke / e2e / regression / balanced
  C. temperature 변동          — codex/Claude 호출 시 적용 (입력엔 hint만 기록)
  D. 입력 perturbation         — autoScenarioEligible=false 후보 일부 제거 / 패턴 일부 제거
  E. priority 강조             — P0 only / all / full coverage
  F. persona                  — teacher 호출 시 적용 (입력엔 hint만 기록)

각 서비스마다 N (기본 30) augmented input 생성. 각 input 은 (subset analysis-summary,
recomputed site-summary, generation hints) 한 묶음.

산출:
  v2/data/teacher_inputs/{site}/aug{NNN}.json
  v2/data/manifests/teacher_inputs_index.json

teacher 가 이 input 을 읽고 시나리오 suite 생성 → v2/data/teacher_outputs/{teacher}/{site}/aug{NNN}.json
"""
from __future__ import annotations

import json
import random
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
SERVICES_DIR = ROOT / "v2" / "data" / "services"
TEACHER_INPUTS_DIR = ROOT / "v2" / "data" / "teacher_inputs"
MANIFEST_DIR = ROOT / "v2" / "data" / "manifests"

# Augmentation 변형 옵션
SUBSET_SIZES = ["small", "medium", "large", "all"]   # A
MIX_VARIANTS = ["balanced", "smoke_heavy", "e2e_heavy", "regression_heavy"]   # B
TEMP_VARIANTS = [0.3, 0.7, 1.0]                       # C — generation 시 적용
PERTURB_VARIANTS = ["none", "drop_low_conf", "drop_some_patterns"]   # D
PRIORITY_VARIANTS = ["P0_only", "all", "full_coverage"]   # E
PERSONA_VARIANTS = ["senior_qa", "junior_tester", "security_qa",
                     "performance_qa", "accessibility_qa"]   # F — generation 시 적용
TEACHERS = ["codex", "claude"]                        # 2 teacher

# Service 별 augmentation 수 정책
DEFAULT_N_PER_SERVICE = 30

random.seed(42)   # 재현성


def subset_size_to_count(size: str, n_pages: int) -> int:
    if size == "small":
        return min(n_pages, max(1, n_pages // 8))           # ~1/8
    if size == "medium":
        return min(n_pages, max(2, n_pages // 3))           # ~1/3
    if size == "large":
        return min(n_pages, max(3, (n_pages * 2) // 3))     # ~2/3
    return n_pages                                          # all


def perturb_pagebrief(pb: dict, mode: str) -> dict:
    """페이지 brief 안의 후보를 perturb 모드에 따라 일부 제거."""
    if mode == "none":
        return pb
    out = dict(pb)
    if mode == "drop_low_conf":
        # autoScenarioEligible=false 인 후보 제거
        for key in ("actionCandidates", "assertionTargets"):
            if key in out:
                out[key] = [c for c in out[key]
                            if not isinstance(c, dict) or c.get("autoScenarioEligible") is not False]
    if mode == "drop_some_patterns":
        # 무작위로 50% 후보만 keep (다양성 perturb)
        for key in ("actionCandidates", "assertionTargets", "elements"):
            if key in out and out[key]:
                arr = list(out[key])
                random.shuffle(arr)
                out[key] = arr[: max(1, len(arr) // 2)]
    return out


def build_subset_site_summary(orig_summary: dict, kept_paths: set[str]) -> dict:
    """site-summary 의 패턴 중 kept_paths 의 페이지에 등장한 것만 남김."""
    out = json.loads(json.dumps(orig_summary))   # deep copy
    site = out.get("site") or {}
    site["analyzedPageCount"] = len(kept_paths)
    site["briefedPageCount"] = len(kept_paths)
    out["site"] = site

    # functionalPatterns 의 representativePaths 가 kept_paths 에 포함되는 것만
    new_patterns = []
    for p in out.get("functionalPatterns") or []:
        rps = set(p.get("representativePaths") or [])
        ops = set(p.get("observedPaths") or [])
        keep_paths_in_pattern = rps & kept_paths or ops & kept_paths
        if keep_paths_in_pattern:
            np = dict(p)
            np["representativePaths"] = sorted(keep_paths_in_pattern)[:3]
            np["observedPaths"] = sorted((set(p.get("observedPaths") or [])) & kept_paths)
            np["observedPageCount"] = len(np["observedPaths"])
            new_patterns.append(np)
    out["functionalPatterns"] = new_patterns

    # scenarioClusters 의 패턴 ID 도 보유 패턴으로 한정
    kept_pids = {p["patternId"] for p in new_patterns}
    new_clusters = {}
    for c, pids in (out.get("scenarioClusters") or {}).items():
        new_clusters[c] = [pid for pid in pids if pid in kept_pids]
    out["scenarioClusters"] = new_clusters
    return out


def build_augmented_input(
    site: str,
    aug_id: str,
    full_analysis: dict,
    full_site_summary: dict,
    *,
    subset_size: str,
    mix: str,
    perturb: str,
    priority: str,
    suggested_temp: float,
    suggested_persona: str,
    suggested_teacher: str,
) -> dict:
    pages = full_analysis.get("pageBriefs") or []
    n_pages = len(pages)
    if n_pages == 0:
        raise ValueError(f"{site}: no pageBriefs")

    # A. subset
    n_keep = subset_size_to_count(subset_size, n_pages)
    if n_keep < n_pages:
        kept_pages = random.sample(pages, n_keep)
    else:
        kept_pages = list(pages)
    kept_paths = {p.get("normalizedPath") or p.get("url") or p.get("artifactSafeName")
                  for p in kept_pages if isinstance(p, dict)}

    # D. perturb 페이지별 적용
    kept_pages = [perturb_pagebrief(p, perturb) for p in kept_pages]

    sub_analysis = dict(full_analysis)
    sub_analysis["pageBriefs"] = kept_pages
    sub_analysis["pageBriefCount"] = len(kept_pages)
    sub_analysis["pageSummaryCount"] = len(kept_pages)
    sub_analysis["augmentation"] = {
        "subset_size": subset_size,
        "perturb": perturb,
        "n_pages_kept": n_keep,
        "n_pages_total": n_pages,
    }

    sub_site_summary = build_subset_site_summary(full_site_summary, kept_paths)
    sub_site_summary["augmentation"] = sub_analysis["augmentation"]

    return {
        "input_id": aug_id,
        "site": site,
        "augmentation": {
            "subset_size": subset_size,         # A
            "mix": mix,                          # B
            "suggested_temperature": suggested_temp,  # C — teacher가 사용
            "perturb": perturb,                  # D
            "priority_focus": priority,          # E
            "suggested_persona": suggested_persona,   # F
            "suggested_teacher": suggested_teacher,
            "n_pages": n_keep,
        },
        "site_summary": sub_site_summary,
        "analysis_summary": sub_analysis,
    }


def augment_site(site: str, n_per_service: int = DEFAULT_N_PER_SERVICE) -> list[Path]:
    site_path = SERVICES_DIR / site
    asum_path = site_path / "analysis-summary.json"
    ssum_path = site_path / "site-summary.json"
    if not (asum_path.exists() and ssum_path.exists()):
        return []
    full_analysis = json.loads(asum_path.read_text(encoding="utf-8"))
    full_site_summary = json.loads(ssum_path.read_text(encoding="utf-8"))

    n_pages = len(full_analysis.get("pageBriefs") or [])
    if n_pages == 0:
        return []

    # 작은 서비스는 augment 수 줄임
    if n_pages == 1:
        n = min(n_per_service, 8)
        sizes = ["all"]
    elif n_pages < 5:
        n = min(n_per_service, 16)
        sizes = ["small", "all"]
    else:
        n = n_per_service
        sizes = SUBSET_SIZES

    out_dir = TEACHER_INPUTS_DIR / site
    out_dir.mkdir(parents=True, exist_ok=True)

    written = []
    for i in range(n):
        aug = build_augmented_input(
            site=site,
            aug_id=f"{site}_aug{i:03d}",
            full_analysis=full_analysis,
            full_site_summary=full_site_summary,
            subset_size=random.choice(sizes),
            mix=random.choice(MIX_VARIANTS),
            perturb=random.choices(PERTURB_VARIANTS, weights=[3, 1, 1])[0],   # none 우세
            priority=random.choice(PRIORITY_VARIANTS),
            suggested_temp=random.choice(TEMP_VARIANTS),
            suggested_persona=random.choice(PERSONA_VARIANTS),
            suggested_teacher=random.choice(TEACHERS),
        )
        out_path = out_dir / f"aug{i:03d}.json"
        out_path.write_text(json.dumps(aug, ensure_ascii=False, indent=2), encoding="utf-8")
        written.append(out_path)

    return written


def main() -> int:
    if not SERVICES_DIR.exists():
        print(f"missing {SERVICES_DIR}; run v2_aggregate_to_service.py first", file=sys.stderr)
        return 1

    n_per_service = int(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_N_PER_SERVICE
    print(f"augmenting {n_per_service} per service...")

    summary = defaultdict(int)
    by_teacher = defaultdict(int)
    total = 0
    for site_dir in sorted(SERVICES_DIR.iterdir()):
        if not site_dir.is_dir():
            continue
        outs = augment_site(site_dir.name, n_per_service=n_per_service)
        if outs:
            summary[site_dir.name] = len(outs)
            total += len(outs)
            print(f"  {site_dir.name:18s} → {len(outs)} augmented inputs")

    # teacher 분배 통계
    for site, n in summary.items():
        # 각 augment 파일의 suggested_teacher 카운트
        for f in (TEACHER_INPUTS_DIR / site).glob("aug*.json"):
            t = json.loads(f.read_text(encoding="utf-8"))["augmentation"]["suggested_teacher"]
            by_teacher[t] += 1

    MANIFEST_DIR.mkdir(parents=True, exist_ok=True)
    (MANIFEST_DIR / "teacher_inputs_index.json").write_text(json.dumps({
        "version": 1,
        "n_per_service_default": n_per_service,
        "total_inputs": total,
        "by_site": dict(summary),
        "by_suggested_teacher": dict(by_teacher),
        "augmentation_options": {
            "subset_sizes": SUBSET_SIZES,
            "mix_variants": MIX_VARIANTS,
            "temp_variants": TEMP_VARIANTS,
            "perturb_variants": PERTURB_VARIANTS,
            "priority_variants": PRIORITY_VARIANTS,
            "persona_variants": PERSONA_VARIANTS,
            "teachers": TEACHERS,
        },
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n총 {total} augmented inputs ({len(summary)} sites)")
    print(f"by teacher: {dict(by_teacher)}")
    print(f"manifest → {MANIFEST_DIR / 'teacher_inputs_index.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
