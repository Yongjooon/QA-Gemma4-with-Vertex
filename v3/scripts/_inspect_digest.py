"""Inspect eligible digest for any site."""
import json
import sys
from pathlib import Path

site = sys.argv[1] if len(sys.argv) > 1 else "comic_naver"
keys_filter = sys.argv[2:] if len(sys.argv) > 2 else None

DIG = Path(__file__).resolve().parent.parent / "data" / site / "_eligible_digest.json"
with open(DIG, "r", encoding="utf-8") as f:
    digest = json.load(f)

for safe, info in digest.items():
    if keys_filter and not any(k in info["normalizedPath"] for k in keys_filter):
        continue
    print(f"\n=== {safe} ({info['normalizedPath']}) :: {info['eligibleCount']} eligible ::")
    for e in info["eligible"][:15]:
        txt = (e.get("text") or "")[:35]
        tu = (e.get("targetUrl") or "")[:55]
        print(f"  {e['nodeId'][-15:]:15s} cat={e['category']:14s} purp={e['purpose']:22s} text='{txt:35s}' target='{tu}'")
