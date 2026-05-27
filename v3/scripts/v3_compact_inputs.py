"""v3 Phase 1 — input compression for SFT training.

Reads each site's site-summary.json + analysis-summary.json and emits a
compact representation (~10K tokens vs ~164K median raw) that preserves
all information the model needs to generate scenarios:

  - Per page: url, normalizedPath, title
  - Per actionCandidate: nodeId, category, purpose, importance, eligible,
    scenarioHints, text (if any), targetUrl (if any)
  - Functional patterns w/ representativePaths (to teach avoid_auto_generation)
  - Drop: exclusionReason, sourceNodeId, pageArtifactSafeName, confidence
    fields, interactionModel (redundant), qualifiedNodeId dup, pageSummaries
    dup (use pageBriefs only), sourceSummary path, redundant page-level hints

Output: v3/data_clean/{site}/compact-input.json
  {
    "site_summary": {...},     # compressed
    "analysis_summary": {...}, # compressed
    "_meta": {"raw_tokens": N, "compact_tokens": M, "compression_ratio": X}
  }

Usage:
  python v3/scripts/v3_compact_inputs.py [--site SITE] [--max-candidates-per-page 50]
"""
from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path

try:
    import tiktoken
    _enc = tiktoken.get_encoding("cl100k_base")
    def tok_count(s): return len(_enc.encode(s))
except Exception:
    def tok_count(s): return len(s) // 3  # rough fallback

V3_ROOT = Path(__file__).resolve().parent.parent

# Site-summary compression: keep only what teacher prompt actually uses
SITE_KEEP_TOP = {"summaryVersion", "site", "pageGroups", "functionalPatterns",
                 "assertionVocabulary", "scenarioClusters", "executionNotes"}
SITE_KEEP_SITE = {"name", "rootHost", "analyzedPageCount", "briefedPageCount"}
SITE_KEEP_PATTERN = {"patternId", "type", "subtype", "description",
                     "representativePageGroups", "representativePaths",
                     "scenarioHints", "assertionHints", "recommendedTestTypes",
                     "scenarioPriority", "executionComplexity", "requiresAuth",
                     "requiresDeferredInteraction", "directGenerationAllowed",
                     "nextActionForGenerator"}

# Candidate compression: drop redundant/internal fields. Use SHORT KEYS for token savings.
# Key map:  n=qualifiedNodeId, c=category, p=purpose, i=importance, e=autoScenarioEligible,
#           t=text, u=targetUrl, h=scenarioHints, a=assertionHints
def _shorten_url(u: str, limit: int = 60) -> str:
    """Strip query string + truncate."""
    if not u:
        return u
    base = u.split("?")[0].split("#")[0]
    return base[:limit] if len(base) > limit else base


import re as _re

_NODE_SUFFIX_RE = _re.compile(r":node-([0-9a-z_-]+)$")


def split_node_id(nid: str) -> tuple[str, str]:
    """Split qualifiedNodeId into (artifactSafeName, nodeNumPart).

    e.g. 'p003_www_xxx:node-27' -> ('p003_www_xxx', '27')
    Falls back to (nid, '') if no match.
    """
    if not nid:
        return "", ""
    m = _NODE_SUFFIX_RE.search(nid)
    if m:
        return nid[: m.start()], m.group(1)
    return nid, ""


def compact_candidate(c: dict, page_artifact: str) -> dict:
    """Compact form — drops page prefix from nodeId (deduplicated per page)."""
    out = {}
    nid = c.get("qualifiedNodeId") or c.get("nodeId")
    if nid:
        artifact, num = split_node_id(nid)
        if artifact == page_artifact and num:
            out["n"] = num  # integer suffix only
        else:
            out["n"] = nid  # fallback: keep full (rare)
    cat = c.get("category")
    if cat:
        out["c"] = cat
    purp = c.get("purpose")
    if purp:
        out["p"] = purp
    imp = c.get("importance")
    if imp and imp != "low":
        out["i"] = imp
    if c.get("autoScenarioEligible"):
        out["e"] = 1
    txt = c.get("text")
    if txt:
        out["t"] = txt[:40]
    url = c.get("targetUrl")
    if url:
        out["u"] = _shorten_url(url)
    return out


def compact_site_summary(ss: dict) -> dict:
    """Drop unused top-level keys + slim each functional pattern."""
    out = {}
    for k in SITE_KEEP_TOP:
        if k not in ss:
            continue
        v = ss[k]
        if k == "site":
            out[k] = {kk: vv for kk, vv in v.items() if kk in SITE_KEEP_SITE}
        elif k == "functionalPatterns":
            # Only keep avoid_auto_generation patterns + high-priority directGenerationAllowed
            slim = []
            for p in v:
                obj = {kk: vv for kk, vv in p.items() if kk in SITE_KEEP_PATTERN}
                # drop empty arrays
                obj = {kk: vv for kk, vv in obj.items() if vv not in (None, [], "")}
                slim.append(obj)
            out[k] = slim
        elif k == "executionNotes":
            # only the structurally important parts
            keep_keys = {"introOverlayPresent", "authSensitivePatterns",
                         "deferredDynamicPatterns", "externalNavigationPatternCount",
                         "lowConfidencePatterns"}
            out[k] = {kk: vv for kk, vv in v.items() if kk in keep_keys and vv not in (None, [], "")}
        else:
            out[k] = v
    return out


def page_importance_score(pg: dict) -> tuple[int, int]:
    """Score for selecting top pages: (-eligible_count, -high_importance_count)."""
    cands = pg.get("actionCandidates") or []
    eligible = sum(1 for c in cands if c.get("autoScenarioEligible"))
    high_imp = sum(1 for c in cands if c.get("importance") == "high")
    return (-eligible, -high_imp)


def compact_analysis(an: dict, max_pages: int = 20, max_cands_per_page: int = 20) -> dict:
    """Aggressive compression:
    - Cap pages to top N (by eligible candidate count)
    - Cap candidates per page to top N (eligible first)
    - Drop pages with 0 eligible candidates (no actionable content)
    - Short keys, drop empty fields
    """
    pages_src = an.get("pageBriefs") or an.get("pageSummaries") or []
    # Sort pages by importance
    pages_sorted = sorted(pages_src, key=page_importance_score)
    # Drop pages with 0 eligible (saves token budget for active pages)
    pages_active = [p for p in pages_sorted
                    if any(c.get("autoScenarioEligible") for c in (p.get("actionCandidates") or []))]
    # If too few active pages, include some with high-importance ineligible candidates
    if len(pages_active) < max_pages:
        pages_active = pages_sorted[:max_pages]
    pages_active = pages_active[:max_pages]

    pages_out = []
    importance_rank = {"high": 0, "medium": 1, "low": 2}
    for pg in pages_active:
        page_artifact = pg.get("artifactSafeName") or ""
        cands = pg.get("actionCandidates") or []
        cands_sorted = sorted(
            cands,
            key=lambda c: (
                0 if c.get("autoScenarioEligible") else 1,
                importance_rank.get(c.get("importance", "low"), 3),
                -float(c.get("candidateConfidence") or 0),
            ),
        )
        cands_keep = [compact_candidate(c, page_artifact) for c in cands_sorted[:max_cands_per_page]]
        pages_out.append({
            "path": pg.get("normalizedPath") or pg.get("url", ""),
            "title": (pg.get("title") or "")[:60],
            "artifact": page_artifact,  # for nodeId reconstruction: {artifact}:node-{n}
            "cands": cands_keep,
        })

    return {
        "host": (an.get("site") or {}).get("rootHost", ""),
        "n_total_pages": len(pages_src),
        "n_kept_pages": len(pages_out),
        "pages": pages_out,
        # Output guide: model reconstructs qualifiedNodeId as f"{artifact}:node-{n}".
        # Key map: n=node-suffix(int or string), c=category, p=purpose,
        #          i=importance(high/medium), e=eligible(1=true), t=text, u=targetUrl
    }


def process_site(site_dir: Path, max_pages: int, max_cands: int) -> dict:
    """Compress one site. Returns stats."""
    ss_path = site_dir / "site-summary.json"
    an_path = site_dir / "analysis-summary.json"
    if not (ss_path.exists() and an_path.exists()):
        return {"site": site_dir.name, "skipped": True, "reason": "missing input"}

    ss = json.loads(ss_path.read_text(encoding="utf-8"))
    an = json.loads(an_path.read_text(encoding="utf-8"))
    raw_text = json.dumps(ss, ensure_ascii=False) + json.dumps(an, ensure_ascii=False)
    raw_tokens = tok_count(raw_text)

    ss_c = compact_site_summary(ss)
    an_c = compact_analysis(an, max_pages=max_pages, max_cands_per_page=max_cands)
    compact_text = json.dumps(ss_c, ensure_ascii=False) + json.dumps(an_c, ensure_ascii=False)
    compact_tokens = tok_count(compact_text)

    out = {
        "site_summary": ss_c,
        "analysis_summary": an_c,
        "_meta": {
            "raw_tokens": raw_tokens,
            "compact_tokens": compact_tokens,
            "compression_ratio": round(raw_tokens / max(compact_tokens, 1), 2),
            "max_pages": max_pages,
            "max_candidates_per_page": max_cands,
            "n_pages_kept": an_c["n_kept_pages"],
            "n_pages_total": an_c["n_total_pages"],
        },
    }
    out_path = site_dir / "compact-input.json"
    out_path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    return {
        "site": site_dir.name,
        "raw_tokens": raw_tokens,
        "compact_tokens": compact_tokens,
        "ratio": round(raw_tokens / max(compact_tokens, 1), 2),
        "n_pages_kept": an_c["n_kept_pages"],
        "n_pages_total": an_c["n_total_pages"],
        "eligible_total": sum(
            1 for p in an_c["pages"] for c in p["cands"] if c.get("e")
        ),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=V3_ROOT)
    parser.add_argument("--source", default="data_clean",
                        help="Subdir under root containing per-site folders (default: data_clean)")
    parser.add_argument("--site", help="Only one site (smoke test)")
    parser.add_argument("--max-pages", type=int, default=15,
                        help="Max pages kept per site (default: 15)")
    parser.add_argument("--max-candidates-per-page", type=int, default=15,
                        help="Max candidates per page (default: 15)")
    args = parser.parse_args()

    sys.stdout.reconfigure(encoding="utf-8")
    src_root = args.root / args.source
    if not src_root.exists():
        sys.exit(f"Source dir not found: {src_root}")

    sites = sorted(d for d in src_root.iterdir() if d.is_dir())
    if args.site:
        sites = [d for d in sites if d.name == args.site]
    print(f"Compressing {len(sites)} sites from {src_root}")

    stats = []
    skipped = 0
    for i, sd in enumerate(sites, 1):
        s = process_site(sd, args.max_pages, args.max_candidates_per_page)
        if s.get("skipped"):
            skipped += 1
            continue
        stats.append(s)
        if i % 20 == 0:
            avg = sum(x["compact_tokens"] for x in stats) / len(stats)
            print(f"  [{i}/{len(sites)}] median compact ~{int(avg):,} tokens")

    if not stats:
        print("No sites processed.")
        return

    raw_tokens = [s["raw_tokens"] for s in stats]
    comp_tokens = [s["compact_tokens"] for s in stats]
    ratios = [s["ratio"] for s in stats]

    def pct(arr, p):
        a = sorted(arr); return a[int(len(a) * p / 100)]

    print(f"\n=== Summary ({len(stats)} sites) ===")
    print(f"  raw tokens:     median {pct(raw_tokens, 50):>9,} / p90 {pct(raw_tokens, 90):>9,} / max {max(raw_tokens):>9,}")
    print(f"  compact tokens: median {pct(comp_tokens, 50):>9,} / p90 {pct(comp_tokens, 90):>9,} / max {max(comp_tokens):>9,}")
    print(f"  ratio:          median {pct(ratios, 50):>6.1f}x / p10 {pct(ratios, 10):>6.1f}x / max {max(ratios):>6.1f}x")
    over_14k = sum(1 for x in comp_tokens if x > 14000)
    over_10k = sum(1 for x in comp_tokens if x > 10000)
    print(f"  compact > 10K:  {over_10k}/{len(stats)} sites")
    print(f"  compact > 14K:  {over_14k}/{len(stats)} sites  (← critical: input budget for max_seq=32K)")

    # Top 10 largest after compression
    top = sorted(stats, key=lambda s: -s["compact_tokens"])[:10]
    print(f"\n=== Top 10 largest after compression ===")
    for s in top:
        print(f"  {s['site']:30s} {s['compact_tokens']:>7,} tok  "
              f"({s['n_pages_kept']}/{s['n_pages_total']} pages, "
              f"{s['eligible_total']} eligible cands, ratio {s['ratio']}x)")

    if skipped:
        print(f"\nSkipped {skipped} sites (missing input)")


if __name__ == "__main__":
    main()
