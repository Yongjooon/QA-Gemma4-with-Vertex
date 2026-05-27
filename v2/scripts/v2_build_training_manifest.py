#!/usr/bin/env python3
"""학습 데이터 manifest 생성.

teacher_outputs/{claude,codex}/ 의 모든 suite를 수집해 학습 데이터 인벤토리를 만든다.

산출:
  v2/data/manifests/training_manifest.json
    {
      summary: {total_files, total_scenarios, by_teacher, by_site, by_category, by_quality},
      files: [
        {teacher, site, aug_id, path, suite_id, n_scenarios, validator_ok,
         avg_reasoning_len, avg_desc_len, avg_title_len, quality_tier,
         categories, augmentation},
      ]
    }

quality_tier:
  - 'manual'    : avgR >= 100 (사람이 직접 만든 detailed reasoning)
  - 'auto-rich' : avgR >= 60  (auto-builder의 정상 출력)
  - 'auto-lean' : avgR >= 30  (codex의 reasoning-less 또는 short auto)
  - 'minimal'   : avgR <  30  (fallback / 매우 sparse)
"""
from __future__ import annotations

import json
import glob
import os
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "v2" / "data" / "manifests"
OUT_PATH = OUT_DIR / "training_manifest.json"


def quality_tier(avg_reasoning_len: float) -> str:
    if avg_reasoning_len >= 100:
        return "manual"
    if avg_reasoning_len >= 60:
        return "auto-rich"
    if avg_reasoning_len >= 30:
        return "auto-lean"
    return "minimal"


def load_one(path: Path, teacher: str) -> dict | None:
    try:
        with open(path, encoding="utf-8") as fh:
            d = json.load(fh)
    except Exception as exc:
        return {"path": str(path), "error": str(exc)}
    suite = d.get("suite") or {}
    scns = suite.get("scenarios") or []
    if not scns:
        return None
    avg_r = sum(len(s.get("reasoning", "") or "") for s in scns) / len(scns)
    avg_d = sum(len(s.get("description", "") or "") for s in scns) / len(scns)
    avg_t = sum(len(s.get("title", "") or "") for s in scns) / len(scns)
    cats = Counter(s.get("category") for s in scns)
    prios = Counter(s.get("priority") for s in scns)
    return {
        "teacher": teacher,
        "site": d.get("site"),
        "aug_id": d.get("aug_id"),
        "path": str(path.relative_to(ROOT)).replace("\\", "/"),
        "suite_id": suite.get("suiteId"),
        "n_scenarios": len(scns),
        "validator_ok": bool(d.get("validation", {}).get("ok")),
        "validator_errors": len(d.get("validation", {}).get("errors") or []),
        "avg_reasoning_len": round(avg_r, 1),
        "avg_desc_len": round(avg_d, 1),
        "avg_title_len": round(avg_t, 1),
        "quality_tier": quality_tier(avg_r),
        "categories": dict(cats),
        "priorities": dict(prios),
        "augmentation": d.get("augmentation"),
    }


def main():
    files = []
    for teacher in ("claude", "codex"):
        teacher_dir = ROOT / "v2" / "data" / "teacher_outputs" / teacher
        if not teacher_dir.exists():
            continue
        for p in sorted(teacher_dir.glob("**/*.json")):
            if "_progress" in p.name:
                continue
            entry = load_one(p, teacher)
            if entry:
                files.append(entry)

    # Summary
    total_scn = sum(f["n_scenarios"] for f in files)
    by_teacher = Counter(f["teacher"] for f in files)
    by_site = Counter(f["site"] for f in files)
    by_quality = Counter(f["quality_tier"] for f in files)
    by_validator = Counter("ok" if f["validator_ok"] else "fail" for f in files)
    cat_counts: Counter = Counter()
    prio_counts: Counter = Counter()
    for f in files:
        cat_counts.update(f["categories"])
        prio_counts.update(f["priorities"])

    # Scenarios by quality tier
    scn_by_quality: Counter = Counter()
    for f in files:
        scn_by_quality[f["quality_tier"]] += f["n_scenarios"]

    # Overlap detection
    seen: dict[tuple[str, str], list[str]] = {}
    for f in files:
        key = (f["site"], f["aug_id"])
        seen.setdefault(key, []).append(f["teacher"])
    overlaps = [(site, aug, teachers) for (site, aug), teachers in seen.items() if len(teachers) > 1]

    summary = {
        "total_files": len(files),
        "total_scenarios": total_scn,
        "by_teacher": dict(by_teacher),
        "by_quality": dict(by_quality),
        "scenarios_by_quality": dict(scn_by_quality),
        "by_validator": dict(by_validator),
        "by_site": dict(by_site),
        "scenarios_by_category": dict(cat_counts),
        "scenarios_by_priority": dict(prio_counts),
        "n_overlapping_inputs": len(overlaps),
        "overlap_samples": [
            {"site": s, "aug": a, "teachers": t}
            for s, a, t in overlaps[:10]
        ],
    }

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as fh:
        json.dump({"summary": summary, "files": files}, fh, ensure_ascii=False, indent=2)

    print(f"wrote {OUT_PATH}")
    print(f"  total files: {summary['total_files']}")
    print(f"  total scenarios: {summary['total_scenarios']}")
    print(f"  by teacher: {summary['by_teacher']}")
    print(f"  by quality: {summary['by_quality']}")
    print(f"  scenarios by quality: {summary['scenarios_by_quality']}")
    print(f"  by site: {len(summary['by_site'])} sites")
    print(f"  scenarios by category: {summary['scenarios_by_category']}")
    print(f"  scenarios by priority: {summary['scenarios_by_priority']}")
    print(f"  overlapping inputs: {summary['n_overlapping_inputs']}")


if __name__ == "__main__":
    main()
