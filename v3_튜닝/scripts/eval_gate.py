#!/usr/bin/env python
"""Phase 4: Stage A2 학습 결과 게이트 평가.

새 어댑터로 5+ 사이트 추론 후 게이트 6개 동시 통과 여부 결정.

사용법:
    python eval_gate.py \\
        --new-outputs-dir v3_튜닝/eval/stage_a2_outputs \\
        --baseline-outputs-dir v3_튜닝/eval/stage_c_outputs \\
        --analysis-dir v3_튜닝/data/site_inputs \\
        --sanity9 v3/eval/qwen3-stage-c-eval-sanity9.json \\
        --out v3_튜닝/eval/phase4_gates.json

게이트 (PLAN.md §2):
    1. step_type_diversity_per_scenario >= 2.5
    2. unique_nodeIds_per_scenario >= 0.3
    3. category_coverage >= 4
    4. multi_page_coverage = total_pages_available
    5. reasoning_duplication_rate <= 0.3
    6. validator_pass_rate 회귀 ≤ -5%p (sanity9 baseline 대비)
    7. non_strict_json_rate 회귀 X

게이트 6번 (validator_pass_rate) 는 별도 validator 호출 필요. 이 스크립트는
1-5번을 자동 측정하고, 6-7번은 sanity9 JSON 에 baseline 이 포함되어 있다고 가정.

Pass: 게이트 1-5 모두 통과 + 6-7 회귀 한계 내.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from measure_metrics import measure, load_json  # noqa: E402


def load_suite(path: Path) -> dict:
    data = load_json(path)
    if isinstance(data, dict) and "suite" in data and "scenarios" not in data:
        return data["suite"]
    return data


def evaluate_site(
    new_output: Path, analysis: Path | None
) -> dict:
    """한 사이트 출력에 대해 1-5번 게이트 측정."""
    suite = load_suite(new_output)
    an = load_json(analysis) if analysis and analysis.exists() else None
    return measure(suite, an)


def evaluate_sanity9(sanity9_path: Path, current_metric: float | None = None) -> dict:
    """sanity9 결과 JSON 에서 baseline validator_pass_rate / non_strict_json_rate
    추출 (필드명은 sanity9 schema 에 따름)."""
    if not sanity9_path.exists():
        return {"available": False, "reason": "sanity9 file not found"}
    data = load_json(sanity9_path)
    # sanity9 의 실제 schema 는 환경마다 다름 — 일반적 키 시도
    baseline = (
        data.get("validator_pass_rate")
        or data.get("metrics", {}).get("validator_pass_rate")
        or data.get("aggregate", {}).get("validator_pass_rate")
    )
    non_strict = (
        data.get("non_strict_json_rate")
        or data.get("metrics", {}).get("non_strict_json_rate")
        or data.get("aggregate", {}).get("non_strict_json_rate")
    )
    return {
        "available": True,
        "baseline_validator_pass_rate": baseline,
        "baseline_non_strict_json_rate": non_strict,
    }


def main():
    if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

    ap = argparse.ArgumentParser()
    ap.add_argument("--new-outputs-dir", required=True,
                    help="Stage A2 어댑터로 생성한 사이트별 추론 출력")
    ap.add_argument("--analysis-dir", required=True,
                    help="사이트별 analysis-summary.json 디렉터리")
    ap.add_argument("--sanity9",
                    help="기존 sanity9 평가 JSON (validator 회귀 비교용)")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    new_dir = Path(args.new_outputs_dir)
    an_dir = Path(args.analysis_dir)

    if not new_dir.exists():
        print(f"[ERROR] {new_dir} 가 존재하지 않습니다. 추론을 먼저 실행하세요.")
        sys.exit(1)

    per_site = {}
    all_gates_pass = True
    for new_file in sorted(new_dir.glob("*.json")):
        site = new_file.stem
        analysis_file = an_dir / site / "analysis-summary.json"
        if not analysis_file.exists():
            analysis_file = an_dir / f"{site}.json"
        metrics = evaluate_site(new_file, analysis_file)
        per_site[site] = metrics
        site_pass = all(
            g.get("pass") is True
            for g in metrics.get("gates", {}).values()
            if g.get("pass") is not None
        )
        if not site_pass:
            all_gates_pass = False
        print(f"\n=== {site} ===")
        print(f"  n_scenarios: {metrics.get('n_scenarios')}")
        for k, g in metrics.get("gates", {}).items():
            ok = g.get("pass")
            sym = "[PASS]" if ok is True else ("[FAIL]" if ok is False else "[N/A]")
            print(f"  {sym} {k}: {g.get('value')}")

    # sanity9 회귀 체크
    sanity9_info = {"available": False}
    if args.sanity9:
        sanity9_info = evaluate_sanity9(Path(args.sanity9))
        print(f"\n=== Sanity9 baseline ===")
        if sanity9_info["available"]:
            print(f"  baseline validator_pass_rate: {sanity9_info.get('baseline_validator_pass_rate')}")
            print(f"  baseline non_strict_json_rate: {sanity9_info.get('baseline_non_strict_json_rate')}")
            print(f"  [수동 검증 필요] 새 어댑터로 sanity9 재실행 후 비교")
        else:
            print(f"  [skip] {sanity9_info.get('reason')}")

    final = {
        "per_site": per_site,
        "sanity9": sanity9_info,
        "all_diversity_gates_passed": all_gates_pass,
        "verdict": "DEPLOY_READY" if all_gates_pass else "RETRAIN_OR_DEBUG",
    }

    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(final, f, ensure_ascii=False, indent=2)

    print(f"\n=== Phase 4 최종 판정 ===")
    print(f"  Diversity gates 모두 통과: {all_gates_pass}")
    print(f"  Verdict: {final['verdict']}")
    print(f"  상세: {args.out}\n")
    if not all_gates_pass:
        print(f"  → Phase 5 (1회 재학습) 진입 권장")


if __name__ == "__main__":
    main()
