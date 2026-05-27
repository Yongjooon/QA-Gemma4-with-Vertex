from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any


MOJIBAKE_MARKERS = set("踰좎뒪濡쒓렇섏씠吏꾩쟾媛숈뿉")


def has_hangul(text: str) -> bool:
    return any("\uac00" <= ch <= "\ud7a3" for ch in text)


def is_urlish(path: str, text: str) -> bool:
    return (
        path.endswith(".url")
        or path.endswith(".targetUrl")
        or text.startswith("http://")
        or text.startswith("https://")
        or (text.startswith("/") and " " not in text)
        or (("?" in text or "=" in text) and "/" in text)
    )


def is_bad_text(text: Any, path: str) -> bool:
    if not isinstance(text, str) or not text:
        return False
    if is_urlish(path, text):
        return False
    if any(ch in text for ch in MOJIBAKE_MARKERS):
        return True
    if text.count("?") >= 3:
        return True
    ascii_letters = sum(ch.isascii() and ch.isalpha() for ch in text)
    if path.endswith((".reasoning", ".title", ".description")) and ascii_letters >= 20 and not has_hangul(text):
        return True
    return False


def walk(obj: Any, path: str = "") -> list[tuple[str, str]]:
    bad: list[tuple[str, str]] = []
    if isinstance(obj, str):
        if is_bad_text(obj, path):
            bad.append((path, obj[:160].replace("\n", " ")))
    elif isinstance(obj, dict):
        for key, value in obj.items():
            bad.extend(walk(value, f"{path}.{key}"))
    elif isinstance(obj, list):
        for idx, value in enumerate(obj):
            bad.extend(walk(value, f"{path}[{idx}]"))
    return bad


def main() -> int:
    paths = [Path(arg) for arg in sys.argv[1:]]
    if not paths:
        paths = sorted(Path("v2/data/teacher_outputs/codex").glob("**/aug*.json"))

    failed = False
    for path in paths:
        record = json.loads(path.read_text(encoding="utf-8"))
        suite = record.get("suite", record)
        bad = walk(suite)
        ok = bool(record.get("validation", {}).get("ok", True))
        if bad or not ok:
            failed = True
            print(f"FAIL {path.as_posix()} bad_strings={len(bad)} validation_ok={ok}")
            for item_path, sample in bad[:10]:
                print(f"  {item_path}: {sample!r}")
        else:
            print(f"PASS {path.as_posix()}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
