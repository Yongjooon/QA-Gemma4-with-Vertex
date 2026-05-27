"""v3 Phase 2-β — synthesize contract-aware DPO pairs from audit findings.

Generates rejected/chosen pairs to teach the model what NOT to produce. Output
format follows TRL DPOTrainer convention:

  {"prompt": str, "chosen": str (JSON), "rejected": str (JSON)}

Sources (target ~8K pairs):
  A. v3/data_avoided/    — avoid_auto_generation pattern scenarios (already separated by T1)
  B. v3/data_ineligible/ — autoScenarioEligible=false target scenarios
  C. Synthesized from v3/data_clean/:
     - nodeId hallucination (swap to different page's nodeId)
     - vacuous matcher (toContainURL='/', count>0)
     - literal valueTemplate (fill('test@example.com') vs ${data.email})
     - container target click (div/section instead of leaf)
     - expect chain (same matcher 5+ times)

For each rejected scenario, the "chosen" counterpart is a random valid scenario
from the same site + same category (when possible). This teaches the model
"given this site + category, prefer THIS pattern, not THAT one".

Usage:
  python v3/scripts/v3_synthesize_dpo_negatives.py [--limit-per-class N]
"""
from __future__ import annotations
import argparse
import copy
import glob
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

V3_ROOT = Path(__file__).resolve().parent.parent
RNG = random.Random(20260512)


def load_suites(root: Path) -> dict[str, list[dict]]:
    """Load all part-files under root. Returns {site: [scenario, ...]}."""
    by_site: dict[str, list[dict]] = defaultdict(list)
    for f in glob.glob(str(root / "*" / "*scenarios*part*.json")):
        try:
            d = json.loads(Path(f).read_text(encoding="utf-8"))
        except Exception:
            continue
        site = Path(f).parent.name
        for scn in d.get("scenarios") or []:
            by_site[site].append(scn)
    return by_site


def load_eligible_nodes(site: str) -> set[str]:
    """All eligible qualifiedNodeIds for a site (from clean data analysis-summary)."""
    p = V3_ROOT / "data_clean" / site / "analysis-summary.json"
    if not p.exists():
        return set()
    try:
        a = json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return set()
    out = set()
    for pg in a.get("pageBriefs") or []:
        for c in pg.get("actionCandidates") or []:
            if c.get("autoScenarioEligible"):
                nid = c.get("qualifiedNodeId") or c.get("nodeId")
                if nid:
                    out.add(nid)
    return out


def find_chosen_for(rejected: dict, candidates_by_cat: dict[str, list[dict]]) -> dict | None:
    """Pick a valid scenario from same site + same category if possible."""
    cat = rejected.get("category")
    pool = candidates_by_cat.get(cat) or []
    if not pool:
        # Fallback: any from same site
        pool = [sc for lst in candidates_by_cat.values() for sc in lst]
    if not pool:
        return None
    return RNG.choice(pool)


# ----- Corruption operators (each takes a valid scenario, returns corrupted) -----

def corrupt_vacuous_matcher(scn: dict) -> dict | None:
    """Set first toContainURL matcher value to '/' OR count to 0."""
    bad = copy.deepcopy(scn)
    for st in bad.get("steps", []):
        if st.get("type") != "expect":
            continue
        a = st.get("assertion") or {}
        m = a.get("matcher")
        if m == "toContainURL":
            a["value"] = "/"
            bad["scenarioId"] = scn["scenarioId"] + "-CORRUPT-VACUOUS"
            return bad
        if m == "toHaveCountGreaterThan":
            a["value"] = 0
            bad["scenarioId"] = scn["scenarioId"] + "-CORRUPT-VACUOUS"
            return bad
    return None


def corrupt_nodeid_hallucination(scn: dict, eligible_nids: set[str]) -> dict | None:
    """Replace target nodeId with a fake one not in eligible set."""
    bad = copy.deepcopy(scn)
    for st in bad.get("steps", []):
        ref = st.get("targetRef") or {}
        nid = ref.get("nodeId")
        if not nid:
            continue
        # Fabricate a fake nodeId (preserve format but unlikely to exist)
        fake = nid.rsplit(":node-", 1)[0] + ":node-99999"
        if fake not in eligible_nids:
            ref["nodeId"] = fake
            bad["scenarioId"] = scn["scenarioId"] + "-CORRUPT-HALLU"
            return bad
    return None


def corrupt_literal_valueTemplate(scn: dict) -> dict | None:
    """Replace ${data.X} valueTemplate with literal string."""
    bad = copy.deepcopy(scn)
    for st in bad.get("steps", []):
        if st.get("type") != "fill":
            continue
        inp = st.get("input") or {}
        vt = inp.get("valueTemplate", "")
        if "${data." in vt:
            inp["valueTemplate"] = "검색어"  # literal placeholder
            bad["scenarioId"] = scn["scenarioId"] + "-CORRUPT-LITERAL"
            return bad
    return None


def corrupt_repeated_expect(scn: dict) -> dict | None:
    """Duplicate first expect step 5 times (consecutive same matcher)."""
    bad = copy.deepcopy(scn)
    steps = bad.get("steps", [])
    for i, st in enumerate(steps):
        if st.get("type") == "expect":
            # Inject 4 duplicates right after this one
            for j in range(4):
                dup = copy.deepcopy(st)
                dup["stepId"] = f"{st['stepId']}-rep{j+1}"
                steps.insert(i + 1 + j, dup)
            bad["scenarioId"] = scn["scenarioId"] + "-CORRUPT-REPEAT"
            return bad
    return None


CORRUPTORS = [
    ("vacuous_matcher", corrupt_vacuous_matcher),
    ("nodeid_hallu", corrupt_nodeid_hallucination),
    ("literal_value", corrupt_literal_valueTemplate),
    ("repeated_expect", corrupt_repeated_expect),
]


# ----- Prompt builder (shared shape with SFT for consistency) -----

def build_prompt_stub(site: str, scenario: dict, ctx: str) -> str:
    """Compact prompt header for DPO. Just enough to anchor the task.

    The full SFT prompt is too long for DPO (we want many pairs). Use a
    minimal anchor + context flag.
    """
    cat = scenario.get("category", "smoke")
    return (
        f"[SITE] {site}\n"
        f"[CATEGORY] {cat}\n"
        f"[CONTEXT] {ctx}\n"
        f"[INSTRUCTION] Generate ONE valid QA scenario JSON object following the "
        f"v3 contract (whitelisted step types, matchers, signals, capture kinds; "
        f"targetRef.nodeId must be eligible; preconditions.url must match target page)."
    )


def serialize_scenario(scn: dict) -> str:
    """Compact JSON representation of a single scenario."""
    return json.dumps(scn, ensure_ascii=False, separators=(",", ":"))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit-per-class", type=int, default=2000,
                        help="Max pairs per violation class (default: 2000)")
    parser.add_argument("--output", type=Path,
                        default=V3_ROOT / "data" / "dpo" / "pre_dpo_pairs.jsonl")
    args = parser.parse_args()

    sys.stdout.reconfigure(encoding="utf-8")
    print("Loading clean / avoided / ineligible scenarios...")

    clean_by_site = load_suites(V3_ROOT / "data_clean")
    avoided_by_site = load_suites(V3_ROOT / "data_avoided")
    ineligible_by_site = load_suites(V3_ROOT / "data_ineligible")

    print(f"  clean:      {sum(len(v) for v in clean_by_site.values()):,} scenarios across {len(clean_by_site)} sites")
    print(f"  avoided:    {sum(len(v) for v in avoided_by_site.values()):,} scenarios across {len(avoided_by_site)} sites")
    print(f"  ineligible: {sum(len(v) for v in ineligible_by_site.values()):,} scenarios across {len(ineligible_by_site)} sites")

    # Build chosen index: site -> category -> [scenario]
    chosen_index: dict[str, dict[str, list[dict]]] = {}
    for site, scns in clean_by_site.items():
        by_cat: dict[str, list[dict]] = defaultdict(list)
        for sc in scns:
            by_cat[sc.get("category", "smoke")].append(sc)
        chosen_index[site] = dict(by_cat)

    pairs: list[dict] = []
    counts = defaultdict(int)

    # Class A — avoided patterns
    for site, scns in avoided_by_site.items():
        if site not in chosen_index:
            continue
        for sc in scns[:args.limit_per_class]:
            chosen = find_chosen_for(sc, chosen_index[site])
            if not chosen:
                continue
            pairs.append({
                "prompt": build_prompt_stub(site, chosen, "avoid_auto_generation_violation"),
                "chosen": serialize_scenario(chosen),
                "rejected": serialize_scenario(sc),
                "_class": "avoided_pattern",
                "_site": site,
            })
            counts["avoided_pattern"] += 1

    # Class B — ineligible target
    for site, scns in ineligible_by_site.items():
        if site not in chosen_index:
            continue
        for sc in scns[:args.limit_per_class]:
            chosen = find_chosen_for(sc, chosen_index[site])
            if not chosen:
                continue
            pairs.append({
                "prompt": build_prompt_stub(site, chosen, "ineligible_target_violation"),
                "chosen": serialize_scenario(chosen),
                "rejected": serialize_scenario(sc),
                "_class": "ineligible_target",
                "_site": site,
            })
            counts["ineligible_target"] += 1

    # Class C — synthesized corruptions from clean
    sites_with_eligible = {s: load_eligible_nodes(s) for s in clean_by_site.keys()}
    for cname, fn in CORRUPTORS:
        produced = 0
        for site, scns in clean_by_site.items():
            if produced >= args.limit_per_class:
                break
            shuffled = scns[:]
            RNG.shuffle(shuffled)
            for sc in shuffled:
                if produced >= args.limit_per_class:
                    break
                if cname == "nodeid_hallu":
                    bad = fn(sc, sites_with_eligible[site])
                else:
                    bad = fn(sc)
                if not bad:
                    continue
                pairs.append({
                    "prompt": build_prompt_stub(site, sc, f"corruption:{cname}"),
                    "chosen": serialize_scenario(sc),
                    "rejected": serialize_scenario(bad),
                    "_class": f"corruption_{cname}",
                    "_site": site,
                })
                counts[f"corruption_{cname}"] += 1
                produced += 1

    # Write output
    args.output.parent.mkdir(parents=True, exist_ok=True)
    RNG.shuffle(pairs)
    with args.output.open("w", encoding="utf-8") as f:
        for p in pairs:
            f.write(json.dumps(p, ensure_ascii=False) + "\n")

    print(f"\n=== Summary ===")
    print(f"  total pairs: {len(pairs):,}")
    for k in sorted(counts):
        print(f"  {k}: {counts[k]:,}")
    print(f"\nOutput: {args.output}")


if __name__ == "__main__":
    main()
