"""Stage 1 SFT JSONL builder.

Converts existing Mind2Web processed flat-text format
(data/processed/mind2web/{train,valid}.jsonl with input_text/output_text)
into the messages format used by Stage 2/3, so the full 3-stage pipeline
shares a single training schema.

Source content already prescribes a strict JSON output schema
({"steps":[{"type","target","value"}]}), so we only:
  - wrap into system/user/assistant
  - keep the original input as user
  - keep the original output as assistant (verified parseable JSON)
  - attach meta (website/domain/subdomain) extracted from prompt header

Output:
  data/qa_stage1/web-action-sft-train.jsonl
  data/qa_stage1/web-action-sft-val.jsonl
"""
from __future__ import annotations
import json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC_TRAIN = ROOT / "data" / "processed" / "mind2web" / "train.jsonl"
SRC_VAL = ROOT / "data" / "processed" / "mind2web" / "valid.jsonl"
OUT_DIR = ROOT / "data" / "qa_stage1"

SYSTEM_TEXT = (
    "You are a web action planner. Given a high-level web task and the target site context, "
    "output the next structured web action sequence as a single valid JSON object with the schema "
    '{"steps":[{"type":"<click|type|fill|select|...>","target":"<element label>","value":"<text or option>"}]}. '
    "Output ONLY the JSON object — no markdown fences, no commentary, no extra fields."
)


META_PATTERNS = {
    "website": re.compile(r"^Website:\s*(.+)$", re.MULTILINE),
    "domain": re.compile(r"^Domain:\s*(.+)$", re.MULTILINE),
    "subdomain": re.compile(r"^Subdomain:\s*(.+)$", re.MULTILINE),
}


def extract_meta(input_text: str) -> dict:
    out = {}
    for k, pat in META_PATTERNS.items():
        m = pat.search(input_text)
        if m:
            out[k] = m.group(1).strip()
    return out


def convert(src: Path, dst: Path) -> tuple[int, int, list[int]]:
    written = 0
    skipped_bad_json = 0
    char_lens: list[int] = []
    with src.open(encoding="utf-8") as fi, dst.open("w", encoding="utf-8") as fo:
        for i, line in enumerate(fi):
            ex = json.loads(line)
            inp = ex["input_text"]
            out = ex["output_text"]
            # Validate that target output is parseable JSON conforming to expected schema
            try:
                parsed = json.loads(out)
                assert isinstance(parsed, dict) and "steps" in parsed and isinstance(parsed["steps"], list)
            except Exception:
                skipped_bad_json += 1
                continue
            # Re-serialize to ensure compact, ensure_ascii=False (saves tokens, preserves unicode)
            target_str = json.dumps(parsed, ensure_ascii=False)
            meta = extract_meta(inp)
            rec = {
                "messages": [
                    {"role": "system", "content": SYSTEM_TEXT},
                    {"role": "user", "content": inp},
                    {"role": "assistant", "content": target_str},
                ],
                "meta": {"sourceIndex": i, **meta},
            }
            fo.write(json.dumps(rec, ensure_ascii=False) + "\n")
            written += 1
            char_lens.append(len(SYSTEM_TEXT) + len(inp) + len(target_str))
    return written, skipped_bad_json, char_lens


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    train_out = OUT_DIR / "web-action-sft-train.jsonl"
    val_out = OUT_DIR / "web-action-sft-val.jsonl"

    tw, ts, tl = convert(SRC_TRAIN, train_out)
    vw, vs, vl = convert(SRC_VAL, val_out)

    all_l = sorted(tl + vl)
    n = len(all_l)
    if n:
        p50, p90, p99 = all_l[n // 2], all_l[int(n * 0.9)], all_l[min(int(n * 0.99), n - 1)]
        print(f"train: written={tw} skipped(bad json)={ts}")
        print(f"val  : written={vw} skipped(bad json)={vs}")
        print(f"char/example: p50={p50} p90={p90} p99={p99} max={all_l[-1]}")
        print(f"~tok (x0.45): p50={int(p50*0.45)} p90={int(p90*0.45)} p99={int(p99*0.45)} max={int(all_l[-1]*0.45)}")
    print(f"out: {train_out}")
    print(f"out: {val_out}")


if __name__ == "__main__":
    main()
