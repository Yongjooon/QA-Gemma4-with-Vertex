"""Teacher (codex 또는 Claude) 데이터 생성 워크플로우 helper.

teacher 가 직접 LLM 호출 (자기 brain) 으로 시나리오 suite 를 생성하는 워크플로우를 보조한다.
이 스크립트 자체는 LLM 을 호출하지 않는다 — 다음 4가지만 함:

  1. next       : 다음 처리 대상 input 파일 N개 알려주기 (resumable)
  2. prompt     : 한 input 에 대해 system+user prompt 출력 (teacher 가 그대로 사용)
  3. save       : teacher 가 생성한 출력 (suite JSON) 저장 + validator 통과 여부 기록
  4. progress   : teacher 별 진행 통계
  5. assignments: input 의 suggested_teacher 분포

산출물:
  v2/data/teacher_outputs/{teacher}/{site}/{aug_id}.json    — teacher 출력 (suite + validation)
  v2/data/teacher_outputs/{teacher}/_progress.jsonl         — 진행 로그 (append-only)

사용 예:
  python v2/scripts/v2_teacher_runner.py next --teacher codex --batch 3
  python v2/scripts/v2_teacher_runner.py prompt --input v2/data/teacher_inputs/naver/aug000.json
  python v2/scripts/v2_teacher_runner.py save --input v2/data/teacher_inputs/naver/aug000.json \\
                                                --output /tmp/codex_output.json --teacher codex
  python v2/scripts/v2_teacher_runner.py progress
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT_DIR = Path(__file__).parent
TEACHER_INPUTS_DIR = ROOT / "v2" / "data" / "teacher_inputs"
TEACHER_OUTPUTS_DIR = ROOT / "v2" / "data" / "teacher_outputs"
INDEX_PATH = ROOT / "v2" / "data" / "manifests" / "teacher_inputs_index.json"

sys.path.insert(0, str(SCRIPT_DIR))
from v2_archetype_prompts import build_prompt   # noqa: E402
from v2_validate_suite import validate_suite     # noqa: E402

VALID_TEACHERS = ("codex", "claude")


# ─────────── 헬퍼 ───────────
def parse_input_id(input_path: Path) -> tuple[str, str]:
    """v2/data/teacher_inputs/{site}/aug{NNN}.json → (site, aug_id)."""
    return input_path.parent.name, input_path.stem


def output_path_for(teacher: str, site: str, aug_id: str) -> Path:
    return TEACHER_OUTPUTS_DIR / teacher / site / f"{aug_id}.json"


def progress_log_path(teacher: str) -> Path:
    return TEACHER_OUTPUTS_DIR / teacher / "_progress.jsonl"


def list_all_inputs(filter_teacher: str | None = None) -> list[Path]:
    """전체 augmented inputs 의 path 리스트.
    filter_teacher 가 주어지면 augmentation.suggested_teacher 가 같은 것만."""
    if not TEACHER_INPUTS_DIR.exists():
        return []
    out = []
    for site_dir in sorted(TEACHER_INPUTS_DIR.iterdir()):
        if not site_dir.is_dir():
            continue
        for f in sorted(site_dir.glob("aug*.json")):
            if filter_teacher:
                aug = json.loads(f.read_text(encoding="utf-8"))
                if aug.get("augmentation", {}).get("suggested_teacher") != filter_teacher:
                    continue
            out.append(f)
    return out


def is_completed(teacher: str, input_path: Path) -> bool:
    """이미 처리된 input 인지 — output 파일 있고 validation 결과가 ok 면 True."""
    site, aug_id = parse_input_id(input_path)
    op = output_path_for(teacher, site, aug_id)
    if not op.exists():
        return False
    try:
        data = json.loads(op.read_text(encoding="utf-8"))
        return bool(data.get("validation", {}).get("ok"))
    except Exception:
        return False


def list_pending(teacher: str, allow_other_teacher: bool = False) -> list[Path]:
    """teacher 에게 할당된 input 중 아직 처리 안된 것 — resumable 핵심."""
    filt = None if allow_other_teacher else teacher
    return [p for p in list_all_inputs(filter_teacher=filt) if not is_completed(teacher, p)]


# ─────────── 커맨드 ───────────
def cmd_next(args) -> int:
    pending = list_pending(args.teacher, allow_other_teacher=args.any)
    if not pending:
        print(f"no pending inputs for teacher='{args.teacher}'", file=sys.stderr)
        return 0
    batch = pending[: args.batch]
    for p in batch:
        site, aug_id = parse_input_id(p)
        aug = json.loads(p.read_text(encoding="utf-8"))
        meta = aug.get("augmentation", {})
        print(json.dumps({
            "input_path": str(p.relative_to(ROOT)).replace("\\", "/"),
            "site": site,
            "aug_id": aug_id,
            "n_pages": meta.get("n_pages"),
            "subset_size": meta.get("subset_size"),
            "mix": meta.get("mix"),
            "perturb": meta.get("perturb"),
            "priority_focus": meta.get("priority_focus"),
            "suggested_persona": meta.get("suggested_persona"),
            "suggested_teacher": meta.get("suggested_teacher"),
            "suggested_temperature": meta.get("suggested_temperature"),
            "output_path": str(output_path_for(args.teacher, site, aug_id).relative_to(ROOT)).replace("\\", "/"),
        }, ensure_ascii=False))
    return 0


def cmd_prompt(args) -> int:
    p = Path(args.input)
    if not p.is_absolute():
        p = ROOT / p
    if not p.exists():
        print(f"input file not found: {p}", file=sys.stderr)
        return 1
    aug = json.loads(p.read_text(encoding="utf-8"))
    prompt = build_prompt(aug)
    if args.format == "json":
        print(json.dumps(prompt, ensure_ascii=False))
    else:
        print("=" * 8 + " SYSTEM " + "=" * 8)
        print(prompt["system"])
        print()
        print("=" * 8 + " USER " + "=" * 8)
        print(prompt["user"])
    return 0


def cmd_save(args) -> int:
    in_path = Path(args.input)
    if not in_path.is_absolute():
        in_path = ROOT / in_path
    out_path = Path(args.output)
    if not out_path.is_absolute():
        out_path = ROOT / out_path
    if not in_path.exists() or not out_path.exists():
        print(f"missing file(s): in={in_path.exists()} out={out_path.exists()}", file=sys.stderr)
        return 1

    aug = json.loads(in_path.read_text(encoding="utf-8"))
    raw = out_path.read_text(encoding="utf-8-sig")   # utf-8-sig 가 BOM 자동 제거

    # raw 가 markdown fence 로 감싸져 있으면 제거
    if "```" in raw:
        import re
        m = re.search(r"```(?:json)?\s*([\s\S]*?)```", raw)
        if m:
            raw = m.group(1).strip()

    try:
        suite = json.loads(raw)
        parse_error = None
    except json.JSONDecodeError as e:
        suite = None
        parse_error = f"line {e.lineno} col {e.colno}: {e.msg}"

    site, aug_id = parse_input_id(in_path)
    target = output_path_for(args.teacher, site, aug_id)
    target.parent.mkdir(parents=True, exist_ok=True)

    if parse_error or suite is None:
        record = {
            "teacher": args.teacher,
            "site": site,
            "aug_id": aug_id,
            "input_path": str(in_path.relative_to(ROOT)).replace("\\", "/"),
            "augmentation": aug.get("augmentation"),
            "raw_output": raw,
            "validation": {"ok": False, "errors": [{"code": "json_parse_error",
                                                     "path": "$", "message": parse_error}]},
            "ts": int(time.time()),
        }
    else:
        result = validate_suite(suite, brief=aug.get("analysis_summary"))
        record = {
            "teacher": args.teacher,
            "site": site,
            "aug_id": aug_id,
            "input_path": str(in_path.relative_to(ROOT)).replace("\\", "/"),
            "augmentation": aug.get("augmentation"),
            "suite": suite,
            "validation": result.to_dict(),
            "ts": int(time.time()),
        }

    target.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")

    # progress log append
    log_path = progress_log_path(args.teacher)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("a", encoding="utf-8") as f:
        f.write(json.dumps({
            "ts": record["ts"],
            "site": site,
            "aug_id": aug_id,
            "ok": record["validation"]["ok"],
            "errors": len(record["validation"].get("errors") or []),
            "scenario_count": (record.get("suite") or {}).get("scenarios", []) and len(record["suite"]["scenarios"]) or 0,
        }, ensure_ascii=False) + "\n")

    status = "PASS" if record["validation"]["ok"] else "FAIL"
    print(f"{status}  {site}/{aug_id}  errors={len(record['validation'].get('errors') or [])}  "
          f"scenarios={(record.get('suite') or {}).get('scenarios') and len(record['suite']['scenarios']) or 0}  "
          f"→ {target.relative_to(ROOT)}")
    return 0 if record["validation"]["ok"] else 2


def cmd_progress(args) -> int:
    teachers = [args.teacher] if args.teacher else list(VALID_TEACHERS)
    print("teacher        total  done  pass  fail  pending")
    print("-" * 55)
    for t in teachers:
        all_assigned = list_all_inputs(filter_teacher=t)
        done = sum(1 for p in all_assigned if (TEACHER_OUTPUTS_DIR / t / parse_input_id(p)[0] / f"{parse_input_id(p)[1]}.json").exists())
        passed = 0
        failed = 0
        for p in all_assigned:
            site, aug_id = parse_input_id(p)
            op = TEACHER_OUTPUTS_DIR / t / site / f"{aug_id}.json"
            if not op.exists():
                continue
            try:
                rec = json.loads(op.read_text(encoding="utf-8"))
                if rec.get("validation", {}).get("ok"):
                    passed += 1
                else:
                    failed += 1
            except Exception:
                failed += 1
        pending = len(all_assigned) - done
        print(f"{t:14s} {len(all_assigned):>5d}  {done:>4d}  {passed:>4d}  {failed:>4d}  {pending:>7d}")
    return 0


def cmd_resume(args) -> int:
    """세션 시작 시 1-command 부트스트랩 - 진행 상태 + 다음 작업 + 노트 한 번에 표시."""
    teacher = args.teacher
    # ASCII-safe (Windows cp949)
    sys.stdout.reconfigure(encoding="utf-8") if hasattr(sys.stdout, "reconfigure") else None
    print(f"========== {teacher.upper()} TEACHER SESSION RESUME ==========")
    # 1. 노트
    notes_path = TEACHER_OUTPUTS_DIR / teacher / "_session_notes.md"
    if notes_path.exists():
        print(f"\n[session notes - {notes_path.relative_to(ROOT)}]")
        notes = notes_path.read_text(encoding="utf-8")
        # 마지막 30 줄만
        lines = notes.splitlines()
        if len(lines) > 30:
            print("... (truncated, last 30 lines)")
            print("\n".join(lines[-30:]))
        else:
            print(notes)
    else:
        print(f"\n[no session notes yet - {notes_path.relative_to(ROOT)}]")

    # 2. progress 통계
    print()
    cmd_progress(argparse.Namespace(teacher=teacher))

    # 3. 다음 작업 1개
    print(f"\n[next pending input for {teacher}]")
    pending = list_pending(teacher)
    if not pending:
        print(f"  [DONE] {teacher} all assigned inputs done. Use --any to process other teacher's inputs.")
        return 0
    next_args = argparse.Namespace(teacher=teacher, batch=1, any=False)
    cmd_next(next_args)

    # 4. 사용 안내
    print(f"\n[next steps]")
    print(f"  1. python v2/scripts/v2_teacher_runner.py prompt --input <input_path>")
    print(f"  2. write scenario suite JSON to v2/.tmp_claude_out.json")
    print(f"  3. python v2/scripts/v2_teacher_runner.py save --teacher {teacher} --input <input> --output v2/.tmp_claude_out.json")
    print(f"  4. repeat from step 1")
    return 0


def cmd_note(args) -> int:
    """_session_notes.md 에 한 줄 append (세션 간 메모)."""
    teacher = args.teacher
    notes_path = TEACHER_OUTPUTS_DIR / teacher / "_session_notes.md"
    notes_path.parent.mkdir(parents=True, exist_ok=True)
    ts = time.strftime("%Y-%m-%d %H:%M:%S")
    with notes_path.open("a", encoding="utf-8") as f:
        f.write(f"- [{ts}] {args.message}\n")
    print(f"appended → {notes_path.relative_to(ROOT)}")
    return 0


def cmd_assignments(args) -> int:
    if not INDEX_PATH.exists():
        print(f"missing manifest: {INDEX_PATH}; run v2_augment.py first", file=sys.stderr)
        return 1
    idx = json.loads(INDEX_PATH.read_text(encoding="utf-8"))
    print(f"total inputs: {idx['total_inputs']}")
    print(f"by suggested_teacher: {idx['by_suggested_teacher']}")
    print(f"by site (top 10):")
    for site, n in sorted(idx["by_site"].items(), key=lambda x: -x[1])[:10]:
        print(f"  {site:18s} {n}")
    return 0


# ─────────── 메인 ───────────
def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)

    sp = sub.add_parser("next", help="다음 처리 대상 input N개 출력")
    sp.add_argument("--teacher", choices=VALID_TEACHERS, required=True)
    sp.add_argument("--batch", type=int, default=1)
    sp.add_argument("--any", action="store_true",
                    help="suggested_teacher 무시 — 다른 teacher 의 input 도 처리 가능")
    sp.set_defaults(func=cmd_next)

    sp = sub.add_parser("prompt", help="한 input 에 대해 system+user prompt 출력")
    sp.add_argument("--input", required=True, help="augmented input json path")
    sp.add_argument("--format", choices=("text", "json"), default="text")
    sp.set_defaults(func=cmd_prompt)

    sp = sub.add_parser("save", help="teacher 출력 저장 + validator 실행")
    sp.add_argument("--input", required=True, help="augmented input json path")
    sp.add_argument("--output", required=True, help="teacher 가 생성한 raw 출력 파일 (suite JSON)")
    sp.add_argument("--teacher", choices=VALID_TEACHERS, required=True)
    sp.set_defaults(func=cmd_save)

    sp = sub.add_parser("progress", help="진행 통계")
    sp.add_argument("--teacher", choices=VALID_TEACHERS, default=None)
    sp.set_defaults(func=cmd_progress)

    sp = sub.add_parser("assignments", help="suggested_teacher 분포 표시")
    sp.set_defaults(func=cmd_assignments)

    sp = sub.add_parser("resume", help="세션 시작 시 1-command 부트스트랩 (notes + progress + next)")
    sp.add_argument("--teacher", choices=VALID_TEACHERS, required=True)
    sp.set_defaults(func=cmd_resume)

    sp = sub.add_parser("note", help="_session_notes.md 에 한 줄 append")
    sp.add_argument("--teacher", choices=VALID_TEACHERS, required=True)
    sp.add_argument("--message", "-m", required=True)
    sp.set_defaults(func=cmd_note)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
