from __future__ import annotations

import argparse
import hashlib
import json
import random
from pathlib import Path
from typing import Any, Iterable

from huggingface_hub import hf_hub_download, list_repo_files


DEFAULT_DATASET_ID = "osunlp/Mind2Web"
DEFAULT_RAW_DIR = Path("data/raw/mind2web")
DEFAULT_OUTPUT_DIR = Path("data/processed/mind2web")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Download and preprocess Mind2Web into text-only JSONL for first-stage training."
    )
    parser.add_argument("--dataset_id", default=DEFAULT_DATASET_ID)
    parser.add_argument("--raw_dir", default=str(DEFAULT_RAW_DIR))
    parser.add_argument("--output_dir", default=str(DEFAULT_OUTPUT_DIR))
    parser.add_argument("--validation_ratio", type=float, default=0.05)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--max_examples", type=int, default=0)
    parser.add_argument(
        "--shard_indices",
        default="",
        help="Optional comma-separated train shard indices, for example '10' or '0,1,2'.",
    )
    parser.add_argument("--upload_gcs_uri", default="")
    parser.add_argument("--force_download", action="store_true")
    # Quality / token-budget filters (Stage 1 improvements)
    parser.add_argument("--min_actions", type=int, default=3,
                        help="Drop records whose action_reprs/actions list is shorter than this.")
    parser.add_argument("--max_chars", type=int, default=12000,
                        help="Drop records whose serialized example exceeds this many chars (≈ tokens × 3.5). "
                             "Defaults to ~3.4K tokens, fitting comfortably in max_seq_length=4096.")
    parser.add_argument("--output_format", choices=("text", "json"), default="json",
                        help="'text' = legacy '1. CLICK ...' lines; "
                             "'json' = {\"steps\":[{\"type\":..., \"target\":..., \"value\":...}]} — "
                             "bridges schema gap to Stage 2 QA contract output.")
    return parser.parse_args()


def list_train_files(dataset_id: str, shard_indices: str = "") -> list[str]:
    files = list_repo_files(dataset_id, repo_type="dataset")
    train_files = [
        path
        for path in files
        if path.startswith("data/train/train_") and path.endswith(".json")
    ]
    if shard_indices.strip():
        wanted = {int(value.strip()) for value in shard_indices.split(",") if value.strip()}
        train_files = [
            path
            for path in train_files
            if natural_train_key(path) in wanted
        ]
    if not train_files:
        raise RuntimeError(f"No train JSON shards found in dataset: {dataset_id}")
    return sorted(train_files, key=natural_train_key)


def natural_train_key(path: str) -> int:
    stem = Path(path).stem
    return int(stem.split("_")[-1])


def download_train_files(
    dataset_id: str, raw_dir: Path, force_download: bool, shard_indices: str
) -> list[Path]:
    raw_dir.mkdir(parents=True, exist_ok=True)
    local_paths: list[Path] = []
    for remote_path in list_train_files(dataset_id, shard_indices):
        print(json.dumps({"event": "download_start", "file": remote_path}), flush=True)
        downloaded = hf_hub_download(
            repo_id=dataset_id,
            repo_type="dataset",
            filename=remote_path,
            local_dir=str(raw_dir),
            force_download=force_download,
        )
        local_paths.append(Path(downloaded))
        print(json.dumps({"event": "download_done", "file": remote_path}), flush=True)
    return local_paths


def iter_records(paths: Iterable[Path]) -> Iterable[dict[str, Any]]:
    for path in paths:
        print(json.dumps({"event": "parse_start", "file": str(path)}), flush=True)
        with path.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
        if not isinstance(data, list):
            raise ValueError(f"Expected top-level list in {path}")
        for record in data:
            if isinstance(record, dict):
                yield record
        print(json.dumps({"event": "parse_done", "file": str(path), "rows": len(data)}), flush=True)


def build_input(record: dict[str, Any]) -> str:
    pieces = [
        "Mind2Web web task",
        f"Website: {record.get('website', '')}",
        f"Domain: {record.get('domain', '')}",
        f"Subdomain: {record.get('subdomain', '')}",
        f"Task: {record.get('confirmed_task', '')}",
        "Generate the next structured web action sequence as JSON: "
        '{"steps":[{"type":"<click|type|select|...>","target":"<element label>","value":"<text or option>"}]} . '
        "Output JSON only, no prose.",
    ]
    return "\n".join(piece for piece in pieces if piece and not piece.endswith(": "))


# Map raw Mind2Web operations to the v2.0 step-type vocabulary used at Stage 2.
# Anything not on this map falls back to "click" (most common).
_OP_MAP = {
    "CLICK": "click", "HOVER": "click", "PRESS_ENTER": "press",
    "TYPE": "fill", "SELECT": "select",
}


def _parse_action_repr(text: str) -> dict[str, str]:
    """Best-effort split of a Mind2Web action_repr like
    '[link]  About -> CLICK' or '[textbox] Search -> TYPE: keyword' into structured fields."""
    raw = str(text).strip()
    target = ""
    op = ""
    value = ""
    if "->" in raw:
        left, right = raw.rsplit("->", 1)
        target = left.strip()
        op_part = right.strip()
        if ":" in op_part:
            op_token, value = (s.strip() for s in op_part.split(":", 1))
        else:
            op_token = op_part
        op = _OP_MAP.get(op_token.upper().split()[0], op_token.lower() or "click")
    else:
        target = raw
        op = "click"
    step: dict[str, str] = {"type": op, "target": target}
    if value:
        step["value"] = value
    return step


def _build_steps_from_record(record: dict[str, Any]) -> list[dict[str, str]]:
    steps: list[dict[str, str]] = []
    action_reprs = record.get("action_reprs")
    if isinstance(action_reprs, list) and action_reprs:
        for a in action_reprs:
            text = str(a).strip()
            if not text:
                continue
            steps.append(_parse_action_repr(text))
        return steps
    actions = record.get("actions")
    if isinstance(actions, list) and actions:
        for a in actions:
            if not isinstance(a, dict):
                continue
            op_raw = (a.get("operation") or {}).get("op", "UNKNOWN")
            value = (a.get("operation") or {}).get("value", "")
            step: dict[str, str] = {"type": _OP_MAP.get(op_raw.upper(), op_raw.lower() or "click")}
            if value:
                step["value"] = str(value)
            steps.append(step)
    return steps


def build_output(record: dict[str, Any], output_format: str = "json") -> str:
    """Stage 1 output. JSON shape pre-trains the Stage 2 schema vocabulary."""
    steps = _build_steps_from_record(record)
    if not steps:
        return ""
    if output_format == "json":
        return json.dumps({"steps": steps}, ensure_ascii=False)
    # legacy text format
    return "\n".join(
        f"{idx}. {s['type'].upper()}"
        + (f" [{s['target']}]" if s.get("target") else "")
        + (f": {s['value']}" if s.get("value") else "")
        for idx, s in enumerate(steps, start=1)
    )


def convert_record(
    record: dict[str, Any],
    output_format: str = "json",
    min_actions: int = 3,
    max_chars: int = 12000,
) -> dict[str, str] | None:
    confirmed_task = record.get("confirmed_task")
    if not isinstance(confirmed_task, str) or not confirmed_task.strip():
        return None
    steps = _build_steps_from_record(record)
    if len(steps) < min_actions:
        return None
    output_text = build_output(record, output_format=output_format).strip()
    if not output_text:
        return None
    input_text = build_input(record).strip()
    if len(input_text) + len(output_text) > max_chars:
        return None
    return {"input_text": input_text, "output_text": output_text}


def stable_split_key(example: dict[str, str], seed: int) -> float:
    digest = hashlib.sha256(
        f"{seed}:{example['input_text']}".encode("utf-8")
    ).hexdigest()
    return int(digest[:12], 16) / float(0xFFFFFFFFFFFF)


def write_jsonl(path: Path, rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def upload_to_gcs(output_dir: Path, gcs_uri: str) -> None:
    if not gcs_uri:
        return
    if not gcs_uri.startswith("gs://"):
        raise ValueError("--upload_gcs_uri must start with gs://")

    import subprocess

    target = gcs_uri.rstrip("/")
    for filename in ("train.jsonl", "valid.jsonl"):
        source = output_dir / filename
        subprocess.run(
            ["gcloud.cmd", "storage", "cp", str(source), f"{target}/{filename}"],
            check=True,
        )


def main() -> None:
    args = parse_args()
    raw_dir = Path(args.raw_dir)
    output_dir = Path(args.output_dir)
    if not 0 < args.validation_ratio < 0.5:
        raise ValueError("--validation_ratio must be between 0 and 0.5")

    shard_paths = download_train_files(
        args.dataset_id, raw_dir, args.force_download, args.shard_indices
    )
    examples: list[dict[str, str]] = []
    domain_counts: dict[str, int] = {}
    seen_total = 0
    dropped_no_task = 0
    dropped_short = 0
    dropped_too_long = 0
    for record in iter_records(shard_paths):
        seen_total += 1
        confirmed = record.get("confirmed_task")
        if not isinstance(confirmed, str) or not confirmed.strip():
            dropped_no_task += 1
            continue
        steps = _build_steps_from_record(record)
        if len(steps) < args.min_actions:
            dropped_short += 1
            continue
        converted = convert_record(
            record,
            output_format=args.output_format,
            min_actions=args.min_actions,
            max_chars=args.max_chars,
        )
        if not converted:
            dropped_too_long += 1
            continue
        domain = str(record.get("domain") or "unknown")
        domain_counts[domain] = domain_counts.get(domain, 0) + 1
        examples.append(converted)
        if args.max_examples and len(examples) >= args.max_examples:
            break

    print(
        json.dumps(
            {
                "event": "filter_stats",
                "seen_total": seen_total,
                "kept": len(examples),
                "dropped_no_task": dropped_no_task,
                "dropped_short_under_min_actions": dropped_short,
                "dropped_too_long_over_max_chars": dropped_too_long,
                "min_actions": args.min_actions,
                "max_chars": args.max_chars,
                "output_format": args.output_format,
                "domain_distribution": dict(sorted(domain_counts.items(), key=lambda kv: -kv[1])),
            },
            ensure_ascii=False,
        ),
        flush=True,
    )

    if len(examples) < 2:
        raise RuntimeError("Not enough converted examples to create train/valid files.")

    random.Random(args.seed).shuffle(examples)
    valid_rows = [
        example
        for example in examples
        if stable_split_key(example, args.seed) < args.validation_ratio
    ]
    if not valid_rows:
        valid_rows = examples[: max(1, int(len(examples) * args.validation_ratio))]
    valid_inputs = {row["input_text"] for row in valid_rows}
    train_rows = [row for row in examples if row["input_text"] not in valid_inputs]

    write_jsonl(output_dir / "train.jsonl", train_rows)
    write_jsonl(output_dir / "valid.jsonl", valid_rows)
    upload_to_gcs(output_dir, args.upload_gcs_uri)

    print(
        json.dumps(
            {
                "event": "mind2web_preprocess_complete",
                "train_file": str(output_dir / "train.jsonl"),
                "validation_file": str(output_dir / "valid.jsonl"),
                "train_examples": len(train_rows),
                "validation_examples": len(valid_rows),
                "uploaded_to": args.upload_gcs_uri or None,
            },
            ensure_ascii=False,
        ),
        flush=True,
    )


if __name__ == "__main__":
    main()
