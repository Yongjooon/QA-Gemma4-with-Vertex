"""v3 Phase 0 minimal cleansing — v3.2 plan §3 Phase 0.

Splits v3/data/{site}/ into 4 output directories based on contract audit findings:

  v3/data_clean/      ← training-ready scenarios (the 88%)
  v3/data_avoided/    ← avoid_auto_generation pattern scenarios (DPO rejected asset)
  v3/data_ineligible/ ← autoScenarioEligible=false target scenarios (DPO rejected asset)
  v3/data_thin/       ← entire site has all parts < 10 scenarios (genius, gmarket)
  v3/data_old_bak/    ← .bak files (DPO chosen/rejected pair candidate)

In-place fixes applied to v3/data_clean output:
  - capture.kind inference for 19 missing-kind cases
  - step type 'action' → 'click' for 24 cases
  - signal 'popupOpened' → 'popupUrlContains' for 6 cases (urlContains derived from targetUrl)
  - page-target path-template normalization for ~144 scenarios with query/path-param mismatch

Outputs:
  v3/scripts/v3_cleanse_report.json  ← per-site counts + per-fix counts + samples

Usage:
  python v3/scripts/v3_cleanse_min.py [--dry-run] [--root v3]
"""
from __future__ import annotations
import argparse
import json
import shutil
from collections import Counter, defaultdict
from pathlib import Path
from typing import Optional

CONTRACT_STEP_TYPES = {"goto", "fill", "click", "expect", "capture", "scroll",
                       "scrollToElement", "waitFor", "select", "check", "uncheck", "press"}
CONTRACT_CAPTURE_KINDS = {"text", "innerText", "textContent", "value", "attribute",
                          "aria", "screenshot", "visible", "url", "scrollY"}
CONTRACT_SIGNALS = {"urlChanged", "urlChangedOptional", "networkRequest", "domChanged",
                    "domChangedOptional", "scrollChanged", "elementVisible",
                    "popupUrlContains"}

STEP_TYPE_MAPPING = {
    "action": "click",  # 24 cases — assume click as most common action
}
SIGNAL_MAPPING = {
    "popupOpened": "popupUrlContains",  # 6 cases — needs urlContains derivation
}
ACTION_STEP_TYPES = {"click", "fill", "select", "check", "uncheck", "press"}


def build_site_index(site_dir: Path) -> tuple[dict, set[str]]:
    """Return (nodeId -> {page_path, eligible, target_url}, avoid_paths set)."""
    node_idx: dict = {}
    avoid_paths: set[str] = set()
    a = site_dir / "analysis-summary.json"
    s = site_dir / "site-summary.json"
    if a.exists():
        try:
            data = json.loads(a.read_text(encoding="utf-8"))
            for pg in (data.get("pageBriefs") or data.get("pageSummaries") or []):
                page = pg.get("page") or pg
                page_path = page.get("normalizedPath") or page.get("url") or ""
                for c in (pg.get("actionCandidates") or []):
                    nid = c.get("qualifiedNodeId") or c.get("nodeId")
                    if not nid:
                        continue
                    node_idx[nid] = {
                        "page_path": page_path,
                        "eligible": bool(c.get("autoScenarioEligible")),
                        "target_url": c.get("targetUrl"),
                    }
        except Exception:
            pass
    if s.exists():
        try:
            data = json.loads(s.read_text(encoding="utf-8"))
            for fp in (data.get("functionalPatterns") or []):
                if fp.get("nextActionForGenerator") == "avoid_auto_generation":
                    for rp in (fp.get("representativePaths") or []):
                        avoid_paths.add(rp)
        except Exception:
            pass
    return node_idx, avoid_paths


def normalize_pre_url(pre_url: str, target_page: str) -> Optional[str]:
    """Try to normalize pre_url to match target_page's template path.

    Returns the normalized path if a sound match is possible, else None.
    Strict: only normalizes when path structure matches.
    """
    if not pre_url or not target_page:
        return None
    pre_no_query = pre_url.split("?")[0].rstrip("/") or "/"
    target = target_page.rstrip("/") or "/"
    if pre_no_query == target:
        # only query-param difference — drop query
        return target_page
    pre_segs = [s for s in pre_no_query.split("/") if s]
    tgt_segs = [s for s in target.split("/") if s]
    if len(pre_segs) != len(tgt_segs):
        return None
    out = []
    for p, t in zip(pre_segs, tgt_segs):
        if t.startswith("{") and t.endswith("}"):
            out.append(t)
        elif p == t:
            out.append(p)
        else:
            return None
    return "/" + "/".join(out)


def infer_capture_kind(step: dict) -> str:
    """Infer capture.kind when missing."""
    if not step.get("targetRef"):
        return "url"  # page-level capture
    cap = step.get("capture") or {}
    if cap.get("attributeName"):
        return "attribute"
    return "text"  # safe default for element capture


def derive_popup_url_contains(step: dict, node_idx: dict) -> Optional[str]:
    """Derive urlContains arg for popupUrlContains signal from target node's targetUrl."""
    ref = step.get("targetRef") or {}
    nid = ref.get("nodeId")
    if nid and node_idx.get(nid):
        url = node_idx[nid].get("target_url") or ""
        if url:
            # Extract domain
            from urllib.parse import urlparse
            try:
                netloc = urlparse(url).netloc
                if netloc:
                    return netloc.replace("www.", "")
            except Exception:
                pass
    return None


def cleanse_scenario(scn: dict, node_idx: dict, fix_counts: Counter) -> tuple[dict, str]:
    """Apply in-place fixes. Return (cleaned_scenario, category).

    Category is one of: 'clean', 'avoided', 'ineligible' — decided by caller
    based on pre_url and step targets. This function only does in-place fixes.
    """
    fixed = json.loads(json.dumps(scn))  # deep copy

    # Determine pre_url for page-target normalization
    pre = fixed.get("preconditions") or []
    pre_url = ""
    pre_step_idx = -1
    for i, p in enumerate(pre):
        if p.get("type") == "goto" and p.get("url"):
            pre_url = p["url"]
            pre_step_idx = i
            break

    all_steps = pre + (fixed.get("steps") or [])
    target_pages = set()
    for st in all_steps:
        ref = st.get("targetRef") or {}
        nid = ref.get("nodeId")
        if nid and node_idx.get(nid):
            tp = node_idx[nid]["page_path"]
            if tp:
                target_pages.add(tp)

    # page-target normalization: if pre_url mismatches but template match works
    if pre_url and target_pages and pre_step_idx >= 0:
        for tp in target_pages:
            if pre_url == tp:
                break  # already match
            normalized = normalize_pre_url(pre_url, tp)
            if normalized and normalized != pre_url:
                pre[pre_step_idx]["url"] = normalized
                fix_counts["page_target_normalize"] += 1
                break

    # In-place step fixes
    for st in (fixed.get("steps") or []) + pre:
        t = st.get("type")
        # step type mapping
        if t in STEP_TYPE_MAPPING:
            st["type"] = STEP_TYPE_MAPPING[t]
            fix_counts[f"step_type_{t}_to_{STEP_TYPE_MAPPING[t]}"] += 1
        # capture.kind inference
        if st.get("type") == "capture":
            cap = st.get("capture") or {}
            if not cap.get("kind"):
                kind = infer_capture_kind(st)
                cap["kind"] = kind
                st["capture"] = cap
                fix_counts[f"capture_kind_inferred_{kind}"] += 1
        # signal mapping
        sigs = st.get("expectedSignals") or []
        for sig in sigs:
            stype = sig.get("type")
            if stype in SIGNAL_MAPPING:
                new_type = SIGNAL_MAPPING[stype]
                sig["type"] = new_type
                fix_counts[f"signal_{stype}_to_{new_type}"] += 1
                if new_type == "popupUrlContains" and not sig.get("urlContains"):
                    derived = derive_popup_url_contains(st, node_idx)
                    if derived:
                        sig["urlContains"] = derived
                        fix_counts["signal_popup_url_derived"] += 1
                    else:
                        sig["urlContains"] = ""  # placeholder; will be removed by validator if invalid
                        fix_counts["signal_popup_url_empty"] += 1

    return fixed, "clean"  # category decided by caller


def categorize_scenario(scn: dict, node_idx: dict, avoid_paths: set[str]) -> str:
    """Return 'avoided' | 'ineligible' | 'clean'."""
    pre = scn.get("preconditions") or []
    pre_url = ""
    for p in pre:
        if p.get("type") == "goto" and p.get("url"):
            pre_url = p["url"]
            break
    # avoid pattern check (strict prefix or exact match on path-without-query)
    pre_no_query = pre_url.split("?")[0] if pre_url else ""
    if pre_no_query and pre_no_query in avoid_paths:
        return "avoided"
    # Check action-step targets for eligibility
    for st in (scn.get("steps") or []):
        if st.get("type") in ACTION_STEP_TYPES:
            ref = st.get("targetRef") or {}
            nid = ref.get("nodeId")
            if nid and node_idx.get(nid):
                if not node_idx[nid]["eligible"]:
                    return "ineligible"
    return "clean"


def process_site(site: str, src_dir: Path, dst_root: Path, fix_counts: Counter,
                 dry_run: bool = False) -> dict:
    """Process one site. Returns site-level stats."""
    site_dir = src_dir / site
    node_idx, avoid_paths = build_site_index(site_dir)
    stats = {"site": site, "n_parts": 0, "n_scenarios": 0,
             "clean": 0, "avoided": 0, "ineligible": 0,
             "avoid_paths": sorted(avoid_paths)[:10]}
    part_files = sorted(site_dir.glob(f"{site}_scenarios_part*.json"))
    if not part_files:
        # try fallback glob
        part_files = sorted(site_dir.glob("*scenarios*part*.json"))

    # Group scenarios by category, preserving part structure
    per_part_split: dict[str, dict[str, list[dict]]] = {}
    for pf in part_files:
        stats["n_parts"] += 1
        try:
            data = json.loads(pf.read_text(encoding="utf-8"))
        except Exception:
            continue
        part_split = {"clean": [], "avoided": [], "ineligible": []}
        for scn in (data.get("scenarios") or []):
            stats["n_scenarios"] += 1
            cat = categorize_scenario(scn, node_idx, avoid_paths)
            stats[cat] += 1
            if cat == "clean":
                fixed, _ = cleanse_scenario(scn, node_idx, fix_counts)
                part_split["clean"].append(fixed)
            else:
                part_split[cat].append(scn)  # keep original for DPO rejected asset
        # Store: filename → split
        per_part_split[pf.name] = {"data": data, "split": part_split}

    if dry_run:
        return stats

    # Decide if site is "thin" (all parts have < 10 scenarios after splitting)
    is_thin = all(len(ps["split"]["clean"]) < 10 for ps in per_part_split.values())
    out_root_name = "data_thin" if is_thin else "data_clean"

    # Write outputs
    for fname, ps in per_part_split.items():
        base = ps["data"]
        for cat, scns in ps["split"].items():
            if not scns:
                continue
            target_root_name = out_root_name if cat == "clean" else f"data_{cat}"
            out_dir = dst_root / target_root_name / site
            out_dir.mkdir(parents=True, exist_ok=True)
            out = {**base, "scenarios": scns}
            (out_dir / fname).write_text(
                json.dumps(out, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )

    # Copy site-summary + analysis-summary to data_clean if not thin (needed for downstream)
    target_root_name = out_root_name
    for support_file in ("site-summary.json", "analysis-summary.json"):
        sp = site_dir / support_file
        if sp.exists():
            (dst_root / target_root_name / site).mkdir(parents=True, exist_ok=True)
            shutil.copy2(sp, dst_root / target_root_name / site / support_file)
            # Also copy to avoided / ineligible dirs (needed for DPO context)
            for cat in ("avoided", "ineligible"):
                cdir = dst_root / f"data_{cat}" / site
                if cdir.exists():
                    shutil.copy2(sp, cdir / support_file)

    # Move .bak files
    bak_files = list(site_dir.glob("*.bak"))
    if bak_files:
        bak_dir = dst_root / "data_old_bak" / site
        bak_dir.mkdir(parents=True, exist_ok=True)
        for bf in bak_files:
            shutil.copy2(bf, bak_dir / bf.name)
        stats["bak_files"] = len(bak_files)

    return stats


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path("v3"),
                        help="v3 root dir (containing data/, scripts/)")
    parser.add_argument("--dry-run", action="store_true",
                        help="Compute stats only, don't write outputs")
    args = parser.parse_args()

    src_dir = args.root / "data"
    dst_root = args.root
    report_path = args.root / "scripts" / "v3_cleanse_report.json"

    if not src_dir.exists():
        raise SystemExit(f"Source dir not found: {src_dir}")

    sites = sorted(d.name for d in src_dir.iterdir() if d.is_dir())
    print(f"Processing {len(sites)} sites from {src_dir} → {dst_root}/data_clean,_avoided,_ineligible,_thin")

    fix_counts: Counter = Counter()
    site_stats: list[dict] = []
    totals = Counter()
    for i, site in enumerate(sites, 1):
        stats = process_site(site, src_dir, dst_root, fix_counts, dry_run=args.dry_run)
        site_stats.append(stats)
        for k in ("n_scenarios", "clean", "avoided", "ineligible"):
            totals[k] += stats.get(k, 0)
        if i % 20 == 0:
            print(f"  [{i}/{len(sites)}] {site} … total scenarios so far: {totals['n_scenarios']}")

    print(f"\n=== Totals ===")
    print(f"  scenarios: {totals['n_scenarios']:,}")
    print(f"  clean:      {totals['clean']:,} ({totals['clean']/max(totals['n_scenarios'],1)*100:.1f}%)")
    print(f"  avoided:    {totals['avoided']:,} ({totals['avoided']/max(totals['n_scenarios'],1)*100:.1f}%)")
    print(f"  ineligible: {totals['ineligible']:,} ({totals['ineligible']/max(totals['n_scenarios'],1)*100:.1f}%)")
    print(f"\n=== In-place fixes ===")
    for k, n in fix_counts.most_common():
        print(f"  {k}: {n}")

    if not args.dry_run:
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps({
            "totals": dict(totals),
            "fixes": dict(fix_counts),
            "sites": site_stats,
        }, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"\nReport written: {report_path}")


if __name__ == "__main__":
    main()
