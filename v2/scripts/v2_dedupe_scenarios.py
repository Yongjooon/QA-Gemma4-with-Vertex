#!/usr/bin/env python3
"""Fix 4: Scenario-level fingerprint deduplication.

같은 step type 시퀀스 + matcher 시퀀스 + category 조합이 한 파일에서 5회 이상 반복되면
random sample 3개만 keep. 파일 단위 drop은 정보 손실이 크므로 시나리오 단위로만 처리.

입력:  v2/data/teacher_outputs_enriched/{teacher}/{site}/aug{NNN}.json (Fix 1, 2 결과)
출력:  v2/data/teacher_outputs_dedupe/{teacher}/{site}/aug{NNN}.json

dedupe 통계는 enrichment 메타에 추가.
"""
from __future__ import annotations

import json
import random
import time
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC_DIRS = [
    ROOT / "v2" / "data" / "teacher_outputs_enriched" / "claude",
    ROOT / "v2" / "data" / "teacher_outputs_enriched" / "codex",
]
DST_ROOT = ROOT / "v2" / "data" / "teacher_outputs_dedupe"
DEDUPE_VERSION = "fingerprint_v1"

SEED = 42
DUPE_THRESHOLD = 5    # 같은 fingerprint 가 N개 이상이면 sample
KEEP_PER_FP = 3       # sample 시 보존 개수


def fingerprint(scn: dict) -> tuple:
    """step type sequence + matcher sequence + category."""
    types = tuple(s.get("type") for s in scn.get("steps") or [])
    matchers = tuple(
        s.get("assertion", {}).get("matcher")
        for s in scn.get("steps") or []
        if s.get("type") == "expect"
    )
    cap_kinds = tuple(
        s.get("capture", {}).get("kind")
        for s in scn.get("steps") or []
        if s.get("type") == "capture"
    )
    sig_types = tuple(
        sig.get("type")
        for s in scn.get("steps") or []
        for sig in (s.get("expectedSignals") or [])
    )
    return (
        scn.get("category"),
        types,
        matchers,
        cap_kinds,
        sig_types,
    )


def dedupe_file(rec: dict, rng: random.Random) -> tuple[dict, int, int]:
    suite = rec.get("suite") or {}
    scns = suite.get("scenarios") or []
    if not scns:
        return rec, 0, 0

    buckets: dict[tuple, list[dict]] = defaultdict(list)
    for s in scns:
        buckets[fingerprint(s)].append(s)

    kept: list[dict] = []
    dropped = 0
    for fp, group in buckets.items():
        if len(group) >= DUPE_THRESHOLD:
            sample = rng.sample(group, KEEP_PER_FP)
            kept.extend(sample)
            dropped += len(group) - len(sample)
        else:
            kept.extend(group)

    # 원래 순서 보존: kept 안의 시나리오를 원본 순서로 재정렬
    order = {id(s): i for i, s in enumerate(scns)}
    kept.sort(key=lambda s: order[id(s)])

    suite["scenarios"] = kept
    rec["dedupe"] = {
        "applied": DEDUPE_VERSION,
        "ts": int(time.time()),
        "n_before": len(scns),
        "n_after": len(kept),
        "n_dropped": dropped,
        "n_unique_fingerprints": len(buckets),
    }
    return rec, len(scns), len(kept)


def main():
    rng = random.Random(SEED)
    DST_ROOT.mkdir(parents=True, exist_ok=True)

    n_files = 0
    n_scn_before = 0
    n_scn_after = 0
    files_with_drops = 0

    for src_dir in SRC_DIRS:
        if not src_dir.exists():
            continue
        teacher = src_dir.name
        files = sorted(src_dir.glob("**/*.json"))
        files = [f for f in files if "_progress" not in f.name]

        for f in files:
            try:
                rec = json.loads(f.read_text(encoding="utf-8"))
            except Exception:
                continue
            rec, before, after = dedupe_file(rec, rng)
            if before == 0:
                continue
            n_scn_before += before
            n_scn_after += after
            if before != after:
                files_with_drops += 1
            rel = f.relative_to(src_dir)
            out_path = DST_ROOT / teacher / rel
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(
                json.dumps(rec, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            n_files += 1

    pct = 100 * (n_scn_before - n_scn_after) / max(n_scn_before, 1)
    print(f"=== Fix 4: Scenario fingerprint dedupe ===")
    print(f"src dirs : {[str(d) for d in SRC_DIRS]}")
    print(f"dst root : {DST_ROOT}")
    print(f"files processed         : {n_files}")
    print(f"files with dedupe drops : {files_with_drops}")
    print(f"scenarios before        : {n_scn_before}")
    print(f"scenarios after         : {n_scn_after}")
    print(f"dedupe rate             : {pct:.1f}%")


if __name__ == "__main__":
    main()
