#!/usr/bin/env python
"""Phase 3b: SFT 학습용 jsonl 데이터셋 빌드.

입력 소스:
    1. v3_튜닝/data/self_generated/<site>/best.json  (Phase 3a 결과)
    2. v3_튜닝/data/manual_augmented/<cat>/*.json    (Phase 3b 수작업)
    3. v3/data_teacher/<site>/*.json                 (validator-pass + diversity 통과만)

출력:
    v3_튜닝/data/train_set.jsonl  (one JSON per line, SFT 형식)

각 라인 스키마:
    {
      "messages": [
        {"role": "system", "content": "..."},
        {"role": "user", "content": "[CONTRACT]...[SITE-SUMMARY]...[ANALYSIS-SUMMARY]..."},
        {"role": "assistant", "content": "<scenarios.json>"}
      ],
      "meta": {
        "source": "self_gen|manual|teacher",
        "site": "naver",
        "category": "search_flow",
        "score": 12.3
      }
    }

품질 필터 (적용 후 분포 보고):
    - validator schema check (있으면)
    - step type diversity >= 2
    - unique nodeIds per scenario >= 0.2
    - 같은 reasoning 50% 초과 X
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).parent))
from measure_metrics import measure  # noqa: E402


SYSTEM_PROMPT = (
    "You are AutoQA, a senior QA engineer that produces a strict JSON test suite "
    "for QA Execution Contract v2 from website analysis data. "
    "Use only page-brief evidence. Generate every stable executable scenario you can; "
    "avoid invented flows, fake nodeIds, and unsupported assertions. "
    "Output JSON only - no markdown, no explanations, no <think> blocks."
)


def load_suite(path: Path) -> dict:
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, dict) and "suite" in data and "scenarios" not in data:
        return data["suite"]
    return data


def passes_quality(suite: dict) -> tuple[bool, str]:
    """SFT 데이터셋 포함 여부 결정."""
    m = measure(suite, None)
    g = m.get("gates", {})
    if m.get("n_scenarios", 0) < 1:
        return False, "no scenarios"
    if m.get("n_scenarios", 0) > 50:
        return False, f"too many scenarios ({m['n_scenarios']})"
    if g.get("step_type_diversity_per_scenario", {}).get("value", 0) < 2.0:
        return False, "step_type_diversity < 2"
    if g.get("unique_nodeIds_per_scenario", {}).get("value", 0) < 0.2:
        return False, "unique_nodeIds_per_scenario < 0.2"
    if g.get("reasoning_duplication_rate", {}).get("value", 1.0) > 0.5:
        return False, "reasoning_duplication > 0.5"
    return True, "ok"


def find_input_pair(site: str, inputs_root: Path) -> tuple[dict, dict] | None:
    """site 디렉터리에서 site-summary + analysis-summary 페어 찾기."""
    site_dir = inputs_root / site
    ss = site_dir / "site-summary.json"
    an = site_dir / "analysis-summary.json"
    if ss.exists() and an.exists():
        with open(ss, encoding="utf-8") as f:
            site_summary = json.load(f)
        with open(an, encoding="utf-8") as f:
            analysis = json.load(f)
        return site_summary, analysis
    return None


def build_user_message(site_summary: dict, analysis: dict) -> str:
    """model_service.py 의 _build_user_message 와 동일 포맷.

    SFT 학습 시 inference 와 동일 prompt 형태로 줘야 함."""
    return (
        "[CONTRACT]\n(contract block - 학습 시 model_service.py 의 _CONTRACT_BLOCK 사용)\n\n"
        "[POLICY]\n(policy block - model_service.py 의 _POLICY_BLOCK)\n\n"
        "[SITE-SUMMARY]\n" + json.dumps(site_summary, ensure_ascii=False) + "\n\n"
        "[ANALYSIS-SUMMARY]\n" + json.dumps(analysis, ensure_ascii=False) + "\n\n"
        "[INSTRUCTION]\n(instruction - model_service.py 의 _INSTRUCTION_BLOCK)"
    )


def main():
    if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

    ap = argparse.ArgumentParser()
    ap.add_argument("--self-gen-dir", default="v3_튜닝/data/self_generated")
    ap.add_argument("--manual-dir", default="v3_튜닝/data/manual_augmented")
    ap.add_argument("--teacher-dir", default="v3/data_teacher",
                    help="기존 teacher data 디렉터리")
    ap.add_argument("--inputs-dir", required=True,
                    help="site-summary/analysis-summary 페어가 있는 디렉터리")
    ap.add_argument("--out", default="v3_튜닝/data/train_set.jsonl")
    ap.add_argument("--max-teacher-per-site", type=int, default=3,
                    help="사이트당 teacher 시나리오 최대 채택 수")
    ap.add_argument("--max-total", type=int, default=200)
    args = ap.parse_args()

    inputs_root = Path(args.inputs_dir)
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    entries: list[dict] = []
    source_counts: Counter = Counter()
    reject_reasons: Counter = Counter()

    # 1. self-generated
    sg_root = Path(args.self_gen_dir)
    if sg_root.exists():
        for best_path in sg_root.glob("*/best.json"):
            site = best_path.parent.name
            suite = load_suite(best_path)
            ok, reason = passes_quality(suite)
            if not ok:
                reject_reasons[f"self_gen:{reason}"] += 1
                continue
            inp = find_input_pair(site, inputs_root)
            if not inp:
                reject_reasons["self_gen:no_input"] += 1
                continue
            site_summary, analysis = inp
            entries.append({
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": build_user_message(site_summary, analysis)},
                    {"role": "assistant", "content": json.dumps(suite, ensure_ascii=False)},
                ],
                "meta": {"source": "self_gen", "site": site}
            })
            source_counts["self_gen"] += 1

    # 2. manual augmented
    man_root = Path(args.manual_dir)
    if man_root.exists():
        for cat_dir in man_root.iterdir():
            if not cat_dir.is_dir():
                continue
            category = cat_dir.name
            for json_path in cat_dir.glob("*.json"):
                if json_path.name.startswith("README") or json_path.name == "manifest.json":
                    continue
                suite = load_suite(json_path)
                # manual 은 quality filter 면제 (수작업 신뢰)
                # site 는 파일명에서 추출 시도 (e.g. search_naver_01.json)
                parts = json_path.stem.split("_")
                site = parts[1] if len(parts) >= 3 else "naver"
                inp = find_input_pair(site, inputs_root)
                if not inp:
                    reject_reasons[f"manual:{category}:no_input_for_{site}"] += 1
                    continue
                site_summary, analysis = inp
                entries.append({
                    "messages": [
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": build_user_message(site_summary, analysis)},
                        {"role": "assistant", "content": json.dumps(suite, ensure_ascii=False)},
                    ],
                    "meta": {"source": "manual", "site": site, "category": category}
                })
                source_counts[f"manual:{category}"] += 1

    # 3. teacher (필터링 strict)
    teacher_root = Path(args.teacher_dir)
    if teacher_root.exists():
        per_site = Counter()
        for site_dir in teacher_root.iterdir():
            if not site_dir.is_dir():
                continue
            site = site_dir.name
            for json_path in site_dir.glob("*.json"):
                if per_site[site] >= args.max_teacher_per_site:
                    break
                try:
                    with open(json_path, encoding="utf-8") as f:
                        data = json.load(f)
                except Exception:
                    continue
                suite = data.get("suite") if isinstance(data, dict) and "suite" in data else data
                if not isinstance(suite, dict) or not suite.get("scenarios"):
                    continue
                ok, reason = passes_quality(suite)
                if not ok:
                    reject_reasons[f"teacher:{reason}"] += 1
                    continue
                inp = find_input_pair(site, inputs_root)
                if not inp:
                    reject_reasons[f"teacher:no_input_for_{site}"] += 1
                    continue
                site_summary, analysis = inp
                entries.append({
                    "messages": [
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": build_user_message(site_summary, analysis)},
                        {"role": "assistant", "content": json.dumps(suite, ensure_ascii=False)},
                    ],
                    "meta": {"source": "teacher", "site": site, "aug": json_path.stem}
                })
                per_site[site] += 1
                source_counts["teacher"] += 1
                if len(entries) >= args.max_total:
                    break
            if len(entries) >= args.max_total:
                break

    # 분포 검증
    if not entries:
        print("[ERROR] No entries collected. Check input directories and inputs-dir.")
        return

    # cap
    entries = entries[:args.max_total]

    # write
    with open(out_path, "w", encoding="utf-8") as f:
        for e in entries:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")

    # final stats: 전체 jsonl 에 대해 step type 분포
    total_step_types: Counter = Counter()
    total_categories: Counter = Counter()
    multi_page_count = 0
    for e in entries:
        assistant = e["messages"][-1]["content"]
        try:
            suite = json.loads(assistant)
        except Exception:
            continue
        paths_used = set()
        for sc in suite.get("scenarios") or []:
            for st in sc.get("steps") or []:
                if st.get("type"):
                    total_step_types[st["type"]] += 1
            for t in sc.get("tags") or []:
                total_categories[t] += 1
            for pre in sc.get("preconditions") or []:
                if pre.get("type") == "goto" and isinstance(pre.get("url"), str):
                    paths_used.add(pre["url"])
        if len(paths_used) >= 2:
            multi_page_count += 1

    total_steps = sum(total_step_types.values())
    print(f"\n=== SFT dataset 빌드 완료 ===")
    print(f"  총 entries  : {len(entries)}")
    print(f"  Output      : {out_path}")
    print(f"\n  Source 분포:")
    for k, v in source_counts.most_common():
        print(f"    {k}: {v}")
    print(f"\n  Step type 분포 (총 {total_steps} steps):")
    for k, v in total_step_types.most_common():
        pct = v / total_steps * 100 if total_steps else 0
        print(f"    {k}: {v} ({pct:.1f}%)")
    print(f"\n  Top categories (tags):")
    for k, v in total_categories.most_common(10):
        print(f"    {k}: {v}")
    print(f"\n  Multi-page scenarios: {multi_page_count}/{len(entries)} ({multi_page_count/len(entries):.0%})")
    if reject_reasons:
        print(f"\n  Reject reasons:")
        for k, v in reject_reasons.most_common(10):
            print(f"    {k}: {v}")

    # 목표 분포 vs 실제
    print(f"\n  목표 분포 비교 (PLAN.md §Phase 3b):")
    targets = {"waitFor": 30, "expect": 30, "click": 25, "capture": 10, "fill": 5, "press": 5}
    for st, target_pct in targets.items():
        actual = total_step_types.get(st, 0)
        actual_pct = actual / total_steps * 100 if total_steps else 0
        delta = actual_pct - target_pct
        symbol = "OK" if abs(delta) < 10 else ("HIGH" if delta > 0 else "LOW")
        print(f"    {st}: 실제 {actual_pct:.1f}% / 목표 {target_pct}% [{symbol}]")


if __name__ == "__main__":
    main()
