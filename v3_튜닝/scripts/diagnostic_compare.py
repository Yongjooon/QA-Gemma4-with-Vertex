#!/usr/bin/env python
"""Phase 2 진단: Stage A vs Stage C 출력 비교.

사용법:
    python diagnostic_compare.py \
        --stage-a-dir v3_튜닝/eval/stage_a_outputs \
        --stage-c-dir v3_튜닝/eval/stage_c_outputs \
        --out v3_튜닝/eval/phase2_diagnostic.json

각 디렉터리에는 사이트별 추론 출력이 있어야 함:
    <dir>/naver.json, <dir>/kakaobank.json, ...

비교 지표 (사이트별):
    - step_type_diversity
    - unique_nodeIds_per_scenario
    - category_coverage
    - reasoning_duplication_rate

분기 판정:
    - Stage A 가 모든 사이트에서 Stage C 보다 명확히 우수
      → Stage A 롤백 권장 (DPO 가 원인)
    - 둘 다 baseline 수준
      → Phase 3 SFT 진입
    - 혼재
      → 사이트별 분석 필요
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# 같은 디렉터리의 measure_metrics import
sys.path.insert(0, str(Path(__file__).parent))
from measure_metrics import measure, load_json  # noqa: E402


def load_suite(path: Path) -> dict:
    data = load_json(path)
    if isinstance(data, dict) and "suite" in data and "scenarios" not in data:
        return data["suite"]
    return data


def compare_one(stage_a_path: Path, stage_c_path: Path, analysis_path: Path | None) -> dict:
    """한 사이트의 Stage A / Stage C 출력 비교."""
    analysis = load_json(analysis_path) if analysis_path and analysis_path.exists() else None
    a_metrics = measure(load_suite(stage_a_path), analysis) if stage_a_path.exists() else None
    c_metrics = measure(load_suite(stage_c_path), analysis) if stage_c_path.exists() else None

    if not a_metrics or not c_metrics:
        return {"error": "missing one or both outputs",
                "stage_a_present": stage_a_path.exists(),
                "stage_c_present": stage_c_path.exists()}

    deltas = {}
    for key in ("step_type_diversity_per_scenario", "unique_nodeIds_per_scenario",
                "category_coverage", "reasoning_duplication_rate"):
        a_val = a_metrics["gates"][key].get("value")
        c_val = c_metrics["gates"][key].get("value")
        if isinstance(a_val, (int, float)) and isinstance(c_val, (int, float)):
            deltas[key] = {
                "stage_a": a_val,
                "stage_c": c_val,
                "delta_a_minus_c": round(a_val - c_val, 3),
                "a_better": (
                    a_val > c_val if key != "reasoning_duplication_rate"
                    else a_val < c_val  # lower is better
                ),
            }
    return {
        "stage_a_gates_passed": a_metrics["gates_passed"],
        "stage_c_gates_passed": c_metrics["gates_passed"],
        "deltas": deltas,
    }


def aggregate(per_site: dict[str, dict]) -> dict:
    """사이트별 비교 결과를 종합해 분기 판정."""
    a_wins = 0
    c_wins = 0
    ties = 0
    total_a_gates = 0
    total_c_gates = 0
    n = 0
    for site, result in per_site.items():
        if "error" in result:
            continue
        n += 1
        a_g = result.get("stage_a_gates_passed", 0)
        c_g = result.get("stage_c_gates_passed", 0)
        total_a_gates += a_g
        total_c_gates += c_g
        if a_g > c_g:
            a_wins += 1
        elif c_g > a_g:
            c_wins += 1
        else:
            ties += 1

    if n == 0:
        verdict = "INSUFFICIENT_DATA"
    elif a_wins / n >= 0.8 and total_a_gates >= total_c_gates + 2:
        verdict = "STAGE_A_BETTER_ROLLBACK_RECOMMENDED"
    elif c_wins / n >= 0.6:
        verdict = "STAGE_C_BETTER_OR_EQUAL_PROCEED_TO_PHASE_3"
    else:
        verdict = "MIXED_ANALYZE_PER_SITE"

    return {
        "sites_compared": n,
        "stage_a_wins": a_wins,
        "stage_c_wins": c_wins,
        "ties": ties,
        "total_gates_passed_stage_a": total_a_gates,
        "total_gates_passed_stage_c": total_c_gates,
        "verdict": verdict,
        "recommendation": {
            "STAGE_A_BETTER_ROLLBACK_RECOMMENDED":
                "Stage A 어댑터로 롤백 + Phase 1 sampling 설정 → 3h 안에 deploy 가능",
            "STAGE_C_BETTER_OR_EQUAL_PROCEED_TO_PHASE_3":
                "두 stage 모두 collapse — Phase 3 (self-gen + manual aug + SFT) 진입",
            "MIXED_ANALYZE_PER_SITE":
                "사이트별 분석 후 결정 — 일반적으로 Phase 3 권장",
            "INSUFFICIENT_DATA":
                "출력 파일 부족 — 추론 다시 실행",
        }.get(verdict, ""),
    }


def main():
    if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

    ap = argparse.ArgumentParser()
    ap.add_argument("--stage-a-dir", required=True)
    ap.add_argument("--stage-c-dir", required=True)
    ap.add_argument("--analysis-dir",
                    help="사이트별 analysis-summary.json 들이 있는 디렉터리 (선택)")
    ap.add_argument("--sites", default="naver,kakaobank,google,11st,musinsa",
                    help="comma-separated site names")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    a_dir = Path(args.stage_a_dir)
    c_dir = Path(args.stage_c_dir)
    an_dir = Path(args.analysis_dir) if args.analysis_dir else None
    sites = [s.strip() for s in args.sites.split(",") if s.strip()]

    per_site: dict[str, dict] = {}
    for site in sites:
        a_path = a_dir / f"{site}.json"
        c_path = c_dir / f"{site}.json"
        an_path = (an_dir / f"{site}.json") if an_dir else None
        per_site[site] = compare_one(a_path, c_path, an_path)

    summary = aggregate(per_site)
    report = {"per_site": per_site, "summary": summary}

    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    print(f"\n=== Phase 2 진단 결과 ===\n")
    print(f"사이트 비교 수: {summary['sites_compared']}")
    print(f"  Stage A 우세: {summary['stage_a_wins']}")
    print(f"  Stage C 우세: {summary['stage_c_wins']}")
    print(f"  동률         : {summary['ties']}")
    print(f"  총 gates: A={summary['total_gates_passed_stage_a']}, C={summary['total_gates_passed_stage_c']}")
    print(f"\n판정: {summary['verdict']}")
    print(f"권장: {summary['recommendation']}\n")
    print(f"상세: {args.out}")


if __name__ == "__main__":
    main()
