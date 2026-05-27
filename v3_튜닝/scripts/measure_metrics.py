#!/usr/bin/env python
"""
v3 튜닝 - 시나리오 출력 품질 지표 측정.

사용법:
    python measure_metrics.py <scenarios.json> [--analysis <analysis-summary.json>] [--out <metrics.json>]

게이트 (PLAN.md §2):
    - step_type 종류 / 시나리오 평균 >= 2.5
    - unique_nodeIds / scenarios >= 0.3
    - category coverage >= 4/7
    - multi_page coverage = 입력 페이지 수 전부
    - validator_pass_rate, non_strict_json_rate 는 별도 (validator.js 호출 필요)

이 스크립트는 다음을 측정:
    1. step_type_diversity_per_scenario (avg)
    2. unique_nodeIds_total
    3. unique_nodeIds_ratio (unique / n_scenarios)
    4. tag/category_coverage
    5. page_coverage (analysis-summary 제공 시)
    6. reasoning_duplication_rate
    7. priority_distribution
    8. tag_distribution
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any


def load_json(path: str | Path) -> Any:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def measure(suite: dict, analysis: dict | None = None) -> dict:
    scenarios = suite.get("scenarios") or []
    n = len(scenarios)
    if n == 0:
        return {"error": "no scenarios"}

    # 1. step type diversity per scenario
    step_type_counts_per_scenario = []
    all_step_types = Counter()
    for sc in scenarios:
        types = [s.get("type") for s in (sc.get("steps") or []) if s.get("type")]
        step_type_counts_per_scenario.append(len(set(types)))
        all_step_types.update(types)
    avg_step_types_per_scenario = (
        sum(step_type_counts_per_scenario) / n if step_type_counts_per_scenario else 0.0
    )

    # 2. unique nodeIds
    all_nodeids = set()
    for sc in scenarios:
        for st in (sc.get("steps") or []):
            tref = st.get("targetRef") or {}
            nid = tref.get("nodeId") if isinstance(tref, dict) else None
            if nid:
                all_nodeids.add(nid)
            a = st.get("assertion") or {}
            atref = a.get("targetRef") if isinstance(a, dict) else None
            if isinstance(atref, dict):
                anid = atref.get("nodeId")
                if anid:
                    all_nodeids.add(anid)

    # 3. tag / category coverage
    all_tags = Counter()
    for sc in scenarios:
        for tag in (sc.get("tags") or []):
            all_tags[tag] += 1
    category_tags = {t for t in all_tags if t.startswith("@") and t not in ("@smoke", "@regression")}

    # 4. page coverage
    paths_used = set()
    for sc in scenarios:
        for pre in (sc.get("preconditions") or []):
            if pre.get("type") == "goto" and isinstance(pre.get("url"), str):
                paths_used.add(pre["url"])
    total_pages_available = None
    if analysis:
        page_summaries = analysis.get("pageSummaries") or analysis.get("pageBriefs") or []
        total_pages_available = len(page_summaries)

    # 5. reasoning duplication
    reasonings = [sc.get("reasoning", "") for sc in scenarios if sc.get("reasoning")]
    reasoning_dup_rate = 0.0
    if reasonings:
        most_common_count = Counter(reasonings).most_common(1)[0][1]
        reasoning_dup_rate = most_common_count / len(reasonings)

    # 6. priority distribution
    priority_dist = Counter(sc.get("priority", "?") for sc in scenarios)

    # 7. title diversity
    titles = [sc.get("title", "") for sc in scenarios if sc.get("title")]
    unique_titles = len(set(titles))

    # 8. ratio metrics
    nodeid_per_scenario = len(all_nodeids) / n if n else 0.0

    # Gate evaluation
    gates = {
        "step_type_diversity_per_scenario": {
            "value": round(avg_step_types_per_scenario, 2),
            "gate": 2.5,
            "pass": avg_step_types_per_scenario >= 2.5,
        },
        "unique_nodeIds_per_scenario": {
            "value": round(nodeid_per_scenario, 3),
            "gate": 0.3,
            "pass": nodeid_per_scenario >= 0.3,
        },
        "category_coverage": {
            "value": len(category_tags),
            "categories": sorted(category_tags),
            "gate": 4,
            "pass": len(category_tags) >= 4,
        },
        "multi_page_coverage": {
            "value": len(paths_used),
            "paths": sorted(paths_used),
            "total_pages_available": total_pages_available,
            "pass": (
                len(paths_used) >= total_pages_available
                if total_pages_available
                else None
            ),
        },
        "reasoning_duplication_rate": {
            "value": round(reasoning_dup_rate, 3),
            "gate_max": 0.3,
            "pass": reasoning_dup_rate <= 0.3,
        },
    }

    gates_passed = sum(1 for g in gates.values() if g.get("pass") is True)
    gates_total = sum(1 for g in gates.values() if g.get("pass") is not None)

    return {
        "n_scenarios": n,
        "all_step_types_distribution": dict(all_step_types),
        "unique_step_types": len(all_step_types),
        "unique_nodeIds": len(all_nodeids),
        "unique_titles": unique_titles,
        "title_uniqueness_ratio": round(unique_titles / n, 3) if n else 0,
        "priority_distribution": dict(priority_dist),
        "tag_distribution": dict(all_tags.most_common(15)),
        "gates": gates,
        "gates_passed": gates_passed,
        "gates_total_measurable": gates_total,
        "gates_pass_rate": (
            round(gates_passed / gates_total, 2) if gates_total else None
        ),
    }


def print_report(metrics: dict, label: str = "") -> None:
    n = metrics.get("n_scenarios", 0)
    print(f"\n{'=' * 60}")
    if label:
        print(f"  {label}")
    print(f"  Scenarios: {n}")
    print(f"{'=' * 60}\n")

    print(f"  Step types used : {metrics.get('all_step_types_distribution')}")
    print(f"  Unique nodeIds  : {metrics.get('unique_nodeIds')}")
    print(f"  Unique titles   : {metrics.get('unique_titles')} ({metrics.get('title_uniqueness_ratio'):.0%})")
    print(f"  Priorities      : {metrics.get('priority_distribution')}")
    print(f"  Top tags        : {list(metrics.get('tag_distribution', {}).keys())[:5]}")

    print(f"\n  -- Gates --")
    for key, gate in metrics.get("gates", {}).items():
        passed = gate.get("pass")
        symbol = "[PASS]" if passed is True else ("[FAIL]" if passed is False else "[N/A] ")
        val = gate.get("value")
        if "gate" in gate:
            print(f"  {symbol} {key}: {val} (gate >= {gate['gate']})")
        elif "gate_max" in gate:
            print(f"  {symbol} {key}: {val} (gate <= {gate['gate_max']})")
        else:
            print(f"  {symbol} {key}: {val}")
        if key == "category_coverage" and gate.get("categories"):
            print(f"      categories: {gate['categories']}")
        if key == "multi_page_coverage":
            print(f"      paths: {gate.get('paths')}")
            print(f"      pages available: {gate.get('total_pages_available')}")

    pr = metrics.get("gates_pass_rate")
    gp = metrics.get("gates_passed")
    gt = metrics.get("gates_total_measurable")
    if pr is not None:
        print(f"\n  Pass rate: {gp}/{gt} = {pr:.0%}")
    print()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("scenarios", help="scenarios.json (suite output)")
    ap.add_argument("--analysis", help="analysis-summary.json (for page count)")
    ap.add_argument("--out", help="write metrics json here")
    ap.add_argument("--label", default="", help="report label")
    args = ap.parse_args()

    suite_data = load_json(args.scenarios)
    # 입력이 {suite: {...}} 래핑인 경우 처리
    if isinstance(suite_data, dict) and "suite" in suite_data and "scenarios" not in suite_data:
        suite = suite_data["suite"]
    else:
        suite = suite_data

    analysis = load_json(args.analysis) if args.analysis else None
    metrics = measure(suite, analysis)
    print_report(metrics, label=args.label or args.scenarios)

    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(metrics, f, ensure_ascii=False, indent=2)
        print(f"  → metrics saved: {args.out}\n")


if __name__ == "__main__":
    main()
