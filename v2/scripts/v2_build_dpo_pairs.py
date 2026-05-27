#!/usr/bin/env python3
"""Fix 6: DPO chosen/rejected 페어 빌더.

원본 (Fix 1-5 적용 전) teacher_outputs 의 generic auto-built 시나리오를 'rejected',
augmented (Fix 1-5 적용 후) 같은 입력의 manual/codex/enriched 출력을 'chosen' 으로
페어 구성. Stage C DPO 학습용.

페어 매칭 전략:
  같은 (site, aug_id) 의 (claude, codex) 두 teacher 출력을 비교 →
    teacher_outputs 의 quality_tier 가 더 낮은 쪽이 rejected, 높은 쪽이 chosen.

  또는 같은 site 의 다른 aug_id 출력 중 manual reasoning 풍부한 것 vs auto generic 페어.

출력: v2/data/dpo/qwen3-dpo-pairs.jsonl (chosen / rejected raw suite JSON 으로)
       v2/data/dpo/qwen3-dpo-pairs-meta.json (페어링 통계)
"""
from __future__ import annotations

import json
import time
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ORIG = ROOT / "v2" / "data" / "teacher_outputs"            # rejected source (auto-built generic)
ENRICH = ROOT / "v2" / "data" / "teacher_outputs_augmented" # chosen source (Fix 1-5 적용)
INPUTS = ROOT / "v2" / "data" / "teacher_inputs"
DST = ROOT / "v2" / "data" / "dpo"

PAIR_VERSION = "dpo_v1"


def load_record(p: Path) -> dict | None:
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return None


def avg_reasoning_len(rec: dict) -> float:
    scns = (rec.get("suite") or {}).get("scenarios") or []
    if not scns:
        return 0.0
    return sum(len((s.get("reasoning") or "")) for s in scns) / len(scns)


def main():
    DST.mkdir(parents=True, exist_ok=True)

    n_pairs = 0
    n_skipped_same_quality = 0
    n_skipped_no_match = 0
    pairs_jsonl = DST / "qwen3-dpo-pairs.jsonl"

    by_strategy: dict[str, int] = {
        "auto_vs_enriched": 0,        # 같은 file의 (orig, enriched) 페어
        "claude_vs_codex": 0,         # 같은 (site, aug_id) 의 두 teacher 페어
    }

    with pairs_jsonl.open("w", encoding="utf-8") as out_fh:
        # 전략 1: same file (orig generic) vs (enriched specific)
        for orig_p in sorted(ORIG.glob("*/*/*.json")):
            if "_progress" in orig_p.name:
                continue
            teacher = orig_p.parent.parent.name
            site = orig_p.parent.name
            aug_id = orig_p.stem
            enrich_p = ENRICH / teacher / site / f"{aug_id}.json"
            if not enrich_p.exists():
                continue
            orig = load_record(orig_p)
            enriched = load_record(enrich_p)
            if not orig or not enriched:
                continue
            orig_avg = avg_reasoning_len(orig)
            enrich_avg = avg_reasoning_len(enriched)
            # enriched 가 의미있게 더 풍부할 때만 페어
            if enrich_avg < orig_avg + 80:
                n_skipped_same_quality += 1
                continue
            # input prompt 메타 (학습 빌더가 같은 룰로 만들 수 있도록)
            in_path = INPUTS / site / f"{aug_id}.json"
            input_meta = None
            if in_path.exists():
                try:
                    input_meta = json.loads(in_path.read_text(encoding="utf-8"))
                except Exception:
                    pass
            pair = {
                "pair_id": f"{teacher}-{site}-{aug_id}-orig_vs_enriched",
                "strategy": "auto_vs_enriched",
                "site": site,
                "aug_id": aug_id,
                "teacher": teacher,
                "augmentation": orig.get("augmentation"),
                "input_meta_path": str(in_path.relative_to(ROOT)).replace("\\", "/") if in_path.exists() else None,
                "chosen": {
                    "suite": enriched.get("suite"),
                    "avg_reasoning_len": enrich_avg,
                    "source": "teacher_outputs_augmented",
                },
                "rejected": {
                    "suite": orig.get("suite"),
                    "avg_reasoning_len": orig_avg,
                    "source": "teacher_outputs",
                },
            }
            out_fh.write(json.dumps(pair, ensure_ascii=False) + "\n")
            n_pairs += 1
            by_strategy["auto_vs_enriched"] += 1

        # 전략 2: 같은 (site, aug_id) 에 대해 두 teacher 출력 모두 있으면 quality 낮은 쪽 vs 높은 쪽
        seen_keys = set()
        for orig_p in sorted(ORIG.glob("claude/*/*.json")):
            if "_progress" in orig_p.name:
                continue
            site = orig_p.parent.name
            aug_id = orig_p.stem
            codex_p = ORIG / "codex" / site / f"{aug_id}.json"
            if not codex_p.exists():
                continue
            key = (site, aug_id)
            if key in seen_keys:
                continue
            seen_keys.add(key)
            cl = load_record(orig_p)
            cd = load_record(codex_p)
            if not cl or not cd:
                continue
            cl_avg = avg_reasoning_len(cl)
            cd_avg = avg_reasoning_len(cd)
            # codex 는 reasoning 0 → cl 우위 가능. 단 enriched 페어가 더 깨끗하므로 cl 의 enriched 와 codex 의 enriched 페어
            cl_e = load_record(ENRICH / "claude" / site / f"{aug_id}.json")
            cd_e = load_record(ENRICH / "codex" / site / f"{aug_id}.json")
            if not cl_e or not cd_e:
                continue
            cl_e_avg = avg_reasoning_len(cl_e)
            cd_e_avg = avg_reasoning_len(cd_e)
            if abs(cl_e_avg - cd_e_avg) < 50:
                n_skipped_same_quality += 1
                continue
            chosen, rejected = (cl_e, cd_e) if cl_e_avg > cd_e_avg else (cd_e, cl_e)
            chosen_t = "claude" if chosen is cl_e else "codex"
            rejected_t = "claude" if rejected is cl_e else "codex"
            in_path = INPUTS / site / f"{aug_id}.json"
            pair = {
                "pair_id": f"{site}-{aug_id}-{chosen_t}_vs_{rejected_t}",
                "strategy": "claude_vs_codex",
                "site": site,
                "aug_id": aug_id,
                "augmentation": chosen.get("augmentation"),
                "input_meta_path": str(in_path.relative_to(ROOT)).replace("\\", "/") if in_path.exists() else None,
                "chosen": {
                    "teacher": chosen_t,
                    "suite": chosen.get("suite"),
                    "avg_reasoning_len": max(cl_e_avg, cd_e_avg),
                    "source": "teacher_outputs_augmented",
                },
                "rejected": {
                    "teacher": rejected_t,
                    "suite": rejected.get("suite"),
                    "avg_reasoning_len": min(cl_e_avg, cd_e_avg),
                    "source": "teacher_outputs_augmented",
                },
            }
            out_fh.write(json.dumps(pair, ensure_ascii=False) + "\n")
            n_pairs += 1
            by_strategy["claude_vs_codex"] += 1

    meta = {
        "version": PAIR_VERSION,
        "ts": int(time.time()),
        "total_pairs": n_pairs,
        "by_strategy": by_strategy,
        "skipped_same_quality": n_skipped_same_quality,
        "skipped_no_match": n_skipped_no_match,
        "output": str(pairs_jsonl.relative_to(ROOT)).replace("\\", "/"),
    }
    (DST / "qwen3-dpo-pairs-meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print(f"=== Fix 6: DPO pair builder ===")
    print(f"orig dir : {ORIG}")
    print(f"enrich   : {ENRICH}")
    print(f"output   : {pairs_jsonl}")
    print(f"total pairs       : {n_pairs}")
    print(f"by strategy       : {by_strategy}")
    print(f"skipped (same Q)  : {n_skipped_same_quality}")


if __name__ == "__main__":
    main()
