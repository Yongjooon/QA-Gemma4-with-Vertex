"""Process all remaining sites that have analysis-summary.json + site-summary.json
but no _scenarios_part1*.json yet."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _generic_builder import build_scenarios_for_site
from _helpers import validate_site

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

SKIP = {"4insure", "codeit", "comic_naver", "costco", "coupangeats", "daangn", "dailymotion", "daisomall"}

def needs_processing(d):
    if not d.is_dir():
        return False
    if not (d / "analysis-summary.json").exists():
        return False
    if not (d / "site-summary.json").exists():
        return False
    # Skip if any scenarios file already exists
    if list(d.glob("*_scenarios_part1*.json")):
        return False
    return True

def main(limit=None, only=None):
    folders = sorted([d for d in DATA.iterdir() if d.is_dir() and d.name not in SKIP])
    if only:
        folders = [d for d in folders if d.name in only]
    todo = [d for d in folders if needs_processing(d)]
    print(f"Total folders to process: {len(todo)}")
    if limit:
        todo = todo[:limit]
    success_count = 0
    fail_count = 0
    for i, d in enumerate(todo, 1):
        site_name = d.name
        try:
            print(f"\n[{i}/{len(todo)}] >>> {site_name}")
            files = build_scenarios_for_site(site_name)
            if files:
                ok = validate_site(d, files)
                if ok:
                    print(f"  {site_name} 완료")
                    success_count += 1
                else:
                    print(f"  {site_name} VALIDATION ISSUES")
                    fail_count += 1
            else:
                print(f"  {site_name} SKIPPED (no eligible elements)")
                fail_count += 1
            # cleanup digest if exists
            digest = d / "_eligible_digest.json"
            if digest.exists():
                digest.unlink()
        except Exception as e:
            print(f"  {site_name} ERROR: {e}")
            fail_count += 1
    print(f"\n=== Summary: {success_count} succeeded, {fail_count} failed/skipped ===")

if __name__ == "__main__":
    args = sys.argv[1:]
    limit = None
    only = None
    if args:
        if args[0].isdigit():
            limit = int(args[0])
        else:
            only = set(args)
    main(limit=limit, only=only)
