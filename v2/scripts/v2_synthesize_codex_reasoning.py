#!/usr/bin/env python3
"""Fix 1: Codex teacher_outputs 의 시나리오에 reasoning 필드 합성.

Codex 산출물은 reasoning 필드가 비어있으나 title/description/tags/steps 메타가 양호함.
augmentation 메타 + scenario 자체 메타 + step pattern 분석으로 reasoning 합성하여
thinking-aware 학습 시그널로 승격.

입력:  v2/data/teacher_outputs/codex/{site}/aug{NNN}.json
출력:  v2/data/teacher_outputs_enriched/codex/{site}/aug{NNN}.json

기존 데이터는 그대로 두고 별도 디렉토리에 enrich된 사본을 만듦.
"""
from __future__ import annotations

import json
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "v2" / "data" / "teacher_outputs" / "codex"
DST = ROOT / "v2" / "data" / "teacher_outputs_enriched" / "codex"
ENRICHMENT_VERSION = "codex_reasoning_v1"


# ─── 헬퍼 ─────────────────────────────────────────

def detect_archetype(steps: list[dict]) -> str:
    """step 시퀀스로부터 archetype 추정."""
    if not steps:
        return "unknown"
    types = [s.get("type") for s in steps]
    type_counts = Counter(types)
    has_signals = any(s.get("expectedSignals") for s in steps)
    has_capture = "capture" in types
    has_fill = "fill" in types
    has_click = "click" in types
    n = len(steps)

    if has_fill and has_click:
        return "form_submit_flow"
    if has_capture and any(
        s.get("assertion", {}).get("matcher") == "toChangeFromStored"
        for s in steps
    ):
        return "capture_compare_flow"
    if has_capture:
        return "capture_only"
    if has_click and has_signals:
        return "interaction_with_signal"
    if "scroll" in types or "scrollToElement" in types:
        return "scroll_flow"
    if "waitFor" in types and "expect" in types:
        return "wait_then_assert"
    if type_counts.get("expect", 0) >= 3:
        return "multi_assertion_bundle"
    if n <= 2 and "expect" in types:
        return "smoke_assertion"
    return f"composite_{n}_steps"


def extract_path(scn: dict) -> str:
    pre = (scn.get("preconditions") or [{}])[0]
    if pre.get("type") == "goto":
        return pre.get("url", "") or ""
    # goto step in steps?
    for s in scn.get("steps") or []:
        if s.get("type") == "goto":
            return s.get("url", "") or ""
    return ""


def extract_referenced_pages(scn: dict) -> list[str]:
    """시나리오 step 들이 참조한 page artifactSafeName 집합."""
    pages: set[str] = set()
    def walk(o):
        if isinstance(o, dict):
            if "nodeId" in o and isinstance(o["nodeId"], str):
                p = o["nodeId"].split(":")[0]
                if p:
                    pages.add(p)
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(scn.get("steps") or [])
    return sorted(pages)


def synthesize_reasoning(scn: dict, record: dict) -> str:
    aug = record.get("augmentation") or {}
    site = record.get("site") or ""
    cat = scn.get("category") or "regression"
    pri = scn.get("priority") or "P1"
    title = (scn.get("title") or "").strip()
    desc = (scn.get("description") or "").strip()
    tags = scn.get("tags") or []
    steps = scn.get("steps") or []
    archetype = detect_archetype(steps)
    n_steps = len(steps)
    type_counts = Counter(s.get("type") for s in steps)
    matchers = [
        s.get("assertion", {}).get("matcher")
        for s in steps if s.get("type") == "expect"
    ]
    matcher_set = sorted(set(m for m in matchers if m))
    pages = extract_referenced_pages(scn)
    cross_page = len(pages) > 1
    path = extract_path(scn)

    # tag normalization (drop priority-only tags)
    feature_tags = [t for t in tags if t not in {"@p0", "@p1", "@p2", "@P0", "@P1", "@P2"}]

    intent = desc or title or "scenario intent"

    parts: list[str] = []
    # 1줄: augmentation 정책
    parts.append(
        f"augmentation: mix={aug.get('mix','-')}, persona={aug.get('suggested_persona','-')}, "
        f"priority_focus={aug.get('priority_focus','-')}, perturb={aug.get('perturb','none')}, "
        f"subset={aug.get('subset_size','-')} (n_pages={aug.get('n_pages','?')})."
    )
    # 2줄: site / 시나리오 메타
    parts.append(
        f"site={site}, category={cat}, priority={pri}, archetype={archetype}, "
        f"n_steps={n_steps}, step_types={dict(type_counts)}"
        + (f", matchers={matcher_set}" if matcher_set else "")
        + (", cross_page=True" if cross_page else "")
        + "."
    )
    # 3줄: 의도
    parts.append(f"intent: {intent}")
    # 4줄: 검증 흐름
    flow = (
        f"검증 흐름: precond goto {path or '/'}"
        + (f" → {n_steps} step ({archetype})." if n_steps else ".")
    )
    if feature_tags:
        flow += f" tags={feature_tags}."
    parts.append(flow)
    # 5줄: cross-page 또는 페이지 수 메타
    if pages:
        if len(pages) == 1:
            parts.append(f"target page: {pages[0]}.")
        else:
            parts.append(f"cross-page targets ({len(pages)} pages): {', '.join(pages)}.")
    return "\n".join(parts)


# ─── 메인 ─────────────────────────────────────────

def main():
    DST.mkdir(parents=True, exist_ok=True)
    files = sorted(SRC.glob("**/*.json"))
    files = [f for f in files if "_progress" not in f.name]

    n_files = 0
    n_files_skipped = 0
    n_scenarios_total = 0
    n_scenarios_enriched = 0
    n_scenarios_already = 0
    rlen_sum = 0
    rlen_min = 1e9
    rlen_max = 0

    for f in files:
        try:
            rec = json.loads(f.read_text(encoding="utf-8"))
        except Exception as exc:
            n_files_skipped += 1
            continue
        suite = rec.get("suite")
        if not suite:
            n_files_skipped += 1
            continue
        scns = suite.get("scenarios") or []
        if not scns:
            n_files_skipped += 1
            continue

        for s in scns:
            n_scenarios_total += 1
            if s.get("reasoning"):
                n_scenarios_already += 1
                continue
            r = synthesize_reasoning(s, rec)
            s["reasoning"] = r
            n_scenarios_enriched += 1
            rlen_sum += len(r)
            if len(r) < rlen_min: rlen_min = len(r)
            if len(r) > rlen_max: rlen_max = len(r)

        # 출력
        rel = f.relative_to(SRC)
        out_path = DST / rel
        out_path.parent.mkdir(parents=True, exist_ok=True)
        rec["enrichment"] = {
            "applied": ENRICHMENT_VERSION,
            "ts": int(time.time()),
            "scenarios_enriched": n_scenarios_enriched,
        }
        out_path.write_text(
            json.dumps(rec, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        n_files += 1

    avg = rlen_sum / max(n_scenarios_enriched, 1)
    print(f"=== Fix 1: Codex reasoning synthesis ===")
    print(f"src dir : {SRC}")
    print(f"dst dir : {DST}")
    print(f"files processed   : {n_files}")
    print(f"files skipped     : {n_files_skipped}")
    print(f"scenarios total   : {n_scenarios_total}")
    print(f"  enriched        : {n_scenarios_enriched}")
    print(f"  already had it  : {n_scenarios_already}")
    if n_scenarios_enriched:
        print(f"reasoning length  : avg={avg:.0f}  min={rlen_min}  max={rlen_max}")


if __name__ == "__main__":
    main()
