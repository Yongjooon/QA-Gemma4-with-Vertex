#!/usr/bin/env python3
"""Fix 5 사전: 현재 dedupe된 데이터의 archetype 분포 카운트.

archetype 정의는 step type 시퀀스 + matcher / signal 조합 기준.
부족한 archetype 식별해 다음 단계의 templated 보강 대상 결정.
"""
from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC_DIRS = [
    ROOT / "v2" / "data" / "teacher_outputs_dedupe" / "claude",
    ROOT / "v2" / "data" / "teacher_outputs_dedupe" / "codex",
]


ARCHETYPES = {
    "form_fill_submit":        lambda s: any(st.get("type") == "fill" for st in s.get("steps", [])),
    "capture_compare":         lambda s: any(st.get("type") == "capture" for st in s.get("steps", []))
                                          and any(st.get("assertion", {}).get("matcher") == "toChangeFromStored"
                                                  for st in s.get("steps", [])),
    "capture_only":            lambda s: any(st.get("type") == "capture" for st in s.get("steps", []))
                                          and not any(st.get("assertion", {}).get("matcher") == "toChangeFromStored"
                                                      for st in s.get("steps", [])),
    "scroll_action":           lambda s: any(st.get("type") in ("scroll", "scrollToElement")
                                              for st in s.get("steps", [])),
    "data_variable":           lambda s: "${data." in json.dumps(s),
    "captured_variable":       lambda s: "${captured." in json.dumps(s),
    "negative_assertion":      lambda s: any(st.get("assertion", {}).get("matcher") in
                                              ("toBeHidden", "toSatisfyAny", "textOrAriaStateChanged")
                                              for st in s.get("steps", [])),
    "press_key":               lambda s: any(st.get("type") == "press" for st in s.get("steps", [])),
    "select_dropdown":         lambda s: any(st.get("type") == "select" for st in s.get("steps", [])),
    "check_uncheck":           lambda s: any(st.get("type") in ("check", "uncheck") for st in s.get("steps", [])),
    "click_with_signal":       lambda s: any(st.get("type") == "click" and st.get("expectedSignals")
                                              for st in s.get("steps", [])),
    "wait_then_assert":        lambda s: any(st.get("type") == "waitFor" for st in s.get("steps", []))
                                          and any(st.get("type") == "expect" for st in s.get("steps", [])),
    "smoke_assertion_only":    lambda s: all(st.get("type") in ("expect", "waitFor")
                                              for st in s.get("steps", [])),
    "multi_assertion":         lambda s: sum(1 for st in s.get("steps", []) if st.get("type") == "expect") >= 4,
    "single_step":             lambda s: len(s.get("steps", [])) == 1,
}


def main():
    counts = Counter()
    by_site_arch = defaultdict(Counter)
    total = 0
    n_files = 0

    for src in SRC_DIRS:
        if not src.exists():
            continue
        for f in src.glob("**/*.json"):
            try:
                rec = json.loads(f.read_text(encoding="utf-8"))
            except Exception:
                continue
            site = rec.get("site")
            scns = (rec.get("suite") or {}).get("scenarios") or []
            for s in scns:
                total += 1
                for arch, pred in ARCHETYPES.items():
                    if pred(s):
                        counts[arch] += 1
                        by_site_arch[site][arch] += 1
            n_files += 1

    print(f"=== Archetype distribution audit ===")
    print(f"files scanned   : {n_files}")
    print(f"scenarios total : {total}")
    print()
    print(f"{'archetype':<24} {'count':>8} {'pct':>7}")
    print("-" * 42)
    for arch, n in counts.most_common():
        pct = 100 * n / max(total, 1)
        flag = ""
        if pct < 1:
            flag = "  ← 매우 부족"
        elif pct < 5:
            flag = "  ← 부족"
        print(f"{arch:<24} {n:>8} {pct:>6.1f}%{flag}")

    print()
    print(f"--- 보강 추천 archetype (pct < 5%) ---")
    short = [(a, n) for a, n in counts.items() if 100 * n / max(total, 1) < 5]
    short.sort(key=lambda x: x[1])
    for a, n in short:
        print(f"  {a}: {n} 시나리오")


if __name__ == "__main__":
    main()
