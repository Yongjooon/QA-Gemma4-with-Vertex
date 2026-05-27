"""v3 Phase 2-α — LLM teacher boost.

Two-step manual workflow (no API key required):

  1. python v3/scripts/v3_call_teacher.py prepare-prompts [--limit N] [--site SITE]
     → writes prompt files to v3/data_teacher_prompts/{site}/{aug_id}.md
     → also writes a sites_to_call.txt listing every (site, aug_id) pair to process
     → each .md is the EXACT text to feed into codex CLI

  2. (USER step — outside this script) For each prompt file, run codex CLI:
     Get-Content v3/data_teacher_prompts/{site}/{aug_id}.md |
       codex.exe --ask-for-approval never exec --ephemeral --skip-git-repo-check --sandbox read-only - |
       Out-File v3/data_teacher_responses/{site}/{aug_id}.raw.txt -Encoding utf8
     Or paste manually into any chat UI (ChatGPT, claude.ai, etc.) and save response.

  3. python v3/scripts/v3_call_teacher.py collect-responses
     → reads v3/data_teacher_responses/{site}/{aug_id}.{raw.txt|json}
     → strips codex banner/echo, extracts JSON suite, validates against contract schema
     → writes valid suites to v3/data_teacher/{site}/{aug_id}.json
     → writes invalid to v3/data_teacher_rejected/{site}/{aug_id}.json (DPO asset)

Plan: ~248 prompts across ~120 sites (TOP 30 × 4 aug + form 15 × 3 + mid × 1 + holdout 19 × 1).
"""
from __future__ import annotations
import argparse
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

V3_ROOT = Path(__file__).resolve().parent.parent  # v3/

TEACHER_PROMPT_PATH = V3_ROOT / "docs" / "teacher프롬프트.md"
SCHEMA_PATH = V3_ROOT / "docs" / "suite_schema.json"
CLEAN_DATA_DIR = V3_ROOT / "data_clean"
RAW_DATA_DIR = V3_ROOT / "data"
PROMPT_DIR = V3_ROOT / "data_teacher_prompts"
RESPONSE_DIR = V3_ROOT / "data_teacher_responses"
OUTPUT_DIR = V3_ROOT / "data_teacher"
REJECTED_DIR = V3_ROOT / "data_teacher_rejected"

# ---------- Site list + augmentation plan ----------

TOP_30_SITES = [
    "naver", "baemin", "11st", "calendly", "amazon", "aladin", "kakaobank",
    "youtube", "google", "github", "stripe", "claude", "huggingface",
    "salesforce", "asana", "figma", "audible", "bestbuy", "yes24", "musinsa",
    "wanted", "stackoverflow", "ebay", "samsungcard", "shinhan", "yna",
    "oliveyoung", "29cm", "saramin", "myrealtrip",
]
FORM_HEAVY_15 = [
    "turbotax", "hrblock", "surveymonkey", "calendly", "asana", "slack",
    "salesforce", "stripe", "wooribank", "kbstar", "shinhancard",
    "nhis", "hira", "nts",
]
HOLDOUT_19 = [
    "clien", "en_wikipedia", "fastcampus", "youtube", "wooribank",
    "kakaobank", "slack", "dropbox", "facebook", "instagram",
    "linkedin", "twitter", "reddit", "spotify", "netflix",
    "shopify", "notion",
]

# v3.2.1 cost reduction (2026-05-12):
#   - top30 4 aug → 2 aug (most distinct mixes only)
#   - form-heavy 3 aug → 1 aug
#   - mid-traffic dropped (base clean data already covers)
#   - holdout unchanged (eval ground truth)
# Total: 241 → 76 calls (~13h vs ~40h wall-clock)
AUGMENTATIONS_TOP30 = [
    {"mix": "smoke_heavy", "persona": "senior_qa", "perturb": "none"},
    {"mix": "content_discovery_heavy", "persona": "bug_hunter", "perturb": "none"},
]
AUGMENTATIONS_FORM = [
    {"mix": "form_fill_heavy", "persona": "senior_qa", "perturb": "none"},
]
AUGMENTATIONS_MID: list[dict] = []  # dropped — base clean data sufficient
AUGMENTATIONS_HOLDOUT = [{"mix": "balanced", "persona": "senior_qa", "perturb": "none"}]


@dataclass
class CallPlan:
    site: str
    aug_id: str
    augmentation: dict
    tier: str  # 'top30' | 'form_heavy' | 'mid_traffic' | 'holdout'


def plan_calls(only_site: Optional[str] = None, limit: Optional[int] = None) -> list[CallPlan]:
    calls: list[CallPlan] = []

    def add(site, augs, tier):
        for i, aug in enumerate(augs):
            aug_id = f"aug{i:02d}_{aug['mix']}_{aug['persona']}"
            calls.append(CallPlan(site=site, aug_id=aug_id, augmentation=aug, tier=tier))

    src = CLEAN_DATA_DIR if CLEAN_DATA_DIR.exists() else RAW_DATA_DIR
    all_sites = sorted(d.name for d in src.iterdir() if d.is_dir())
    used = set(TOP_30_SITES) | set(FORM_HEAVY_15) | set(HOLDOUT_19)
    mid_sites = [s for s in all_sites if s not in used]

    for s in TOP_30_SITES:
        if s in all_sites:
            add(s, AUGMENTATIONS_TOP30, "top30")
    for s in FORM_HEAVY_15:
        if s in all_sites and s not in TOP_30_SITES:
            add(s, AUGMENTATIONS_FORM, "form_heavy")
    if AUGMENTATIONS_MID:  # v3.2.1: empty by default
        for s in mid_sites:
            add(s, AUGMENTATIONS_MID, "mid_traffic")
    for s in HOLDOUT_19:
        if s in all_sites:
            add(s, AUGMENTATIONS_HOLDOUT, "holdout")

    if only_site:
        calls = [c for c in calls if c.site == only_site]
    if limit:
        calls = calls[:limit]
    return calls


# ---------- Prompt building ----------

SYSTEM_TEXT = (
    "You are a senior web QA engineer who generates production-quality QA scenario suites "
    "for Playwright automation. You strictly follow the QA Execution Contract.\n\n"
    "Output requirements:\n"
    "- Output ONLY a single valid JSON object (no markdown fences, no explanation, no preamble).\n"
    "- Use only whitelisted step types, matchers, signals, capture kinds.\n"
    "- All nodeId references must EXIST in the provided ANALYSIS-SUMMARY input.\n"
    "- Use only actionCandidates where autoScenarioEligible=true for action steps.\n"
    "- preconditions[0].url must match target nodeId's page.normalizedPath.\n"
    "- Do not generate scenarios for functionalPatterns where "
    "nextActionForGenerator='avoid_auto_generation'.\n"
    "- For popup navigation, use popupUrlContains signal (not urlChanged on current page).\n"
    "- Do not invent element IDs. Do not paraphrase nodeIds.\n"
    "- Do not generate placeholder values like '데이터변수' or '/' — use real data.\n"
    "- Korean text for descriptions/reasoning where natural; English for step types and field names."
)


def build_compact_input(site_dir: Path) -> tuple[dict, dict]:
    compact_path = site_dir / "compact-input.json"
    if compact_path.exists():
        d = json.loads(compact_path.read_text(encoding="utf-8"))
        return d.get("site_summary") or {}, d.get("analysis_summary") or {}
    ss = json.loads((site_dir / "site-summary.json").read_text(encoding="utf-8"))
    asum = json.loads((site_dir / "analysis-summary.json").read_text(encoding="utf-8"))
    return ss, asum


SCENARIO_EXAMPLE_1 = {
    "scenarioId": "EXAMPLE-SMOKE-001",
    "title": "홈 진입 후 첫 hero CTA 버튼 가시성 확인",
    "description": "/ 진입 시 첫 번째 메인 CTA 버튼이 4초 SLA 안에 노출되어 핵심 진입 동선이 살아있는지 확인한다.",
    "category": "smoke",
    "priority": "P0",
    "tags": ["@smoke", "@hero_cta", "@home"],
    "data": {},
    "preconditions": [
        {"stepId": "pre-1", "type": "goto", "url": "/", "timeoutMs": 30000,
         "name": "goto step", "waitUntil": "domcontentloaded"}
    ],
    "steps": [
        {"stepId": "s1", "type": "waitFor",
         "targetRef": {"nodeId": "pXXX_example_:node-N"},
         "waitFor": {"kind": "visible"},
         "timeoutMs": 4000,
         "resolution": {"preferred": "analysisRef", "strict": False},
         "name": "waitFor step"},
        {"stepId": "s2", "type": "expect",
         "assertion": {"matcher": "toBeVisible",
                       "targetRef": {"nodeId": "pXXX_example_:node-N"}},
         "timeoutMs": 5000, "name": "expect step"},
    ],
    "reasoning": "사이트의 핵심 진입 게이트 스모크. hero CTA 가시성 검증."
}

SCENARIO_EXAMPLE_2 = {
    "scenarioId": "EXAMPLE-E2E-001",
    "title": "홈 → /global 진입 (For foreigners 클릭)",
    "description": "/ 에서 CTA 클릭 시 urlChanged 시그널 + URL 검증",
    "category": "e2e",
    "priority": "P0",
    "tags": ["@e2e", "@urlChanged"],
    "data": {},
    "preconditions": [
        {"stepId": "pre-1", "type": "goto", "url": "/", "timeoutMs": 30000,
         "name": "goto step", "waitUntil": "domcontentloaded"}
    ],
    "steps": [
        {"stepId": "s1", "type": "waitFor",
         "targetRef": {"nodeId": "pXXX_example_:node-N"},
         "waitFor": {"kind": "visible"},
         "timeoutMs": 4000,
         "resolution": {"preferred": "analysisRef", "strict": False},
         "name": "waitFor step"},
        {"stepId": "s2", "type": "click",
         "targetRef": {"nodeId": "pXXX_example_:node-N"},
         "expectedSignals": [{"type": "urlChanged", "required": True}],
         "timeoutMs": 8000,
         "resolution": {"preferred": "analysisRef", "strict": False},
         "name": "click step"},
        {"stepId": "s3", "type": "expect",
         "assertion": {"matcher": "toContainURL", "value": "/global"},
         "timeoutMs": 5000, "name": "expect step"},
    ],
    "reasoning": "E2E 페이지 라우팅 검증."
}

EXAMPLE_SUITE_SHAPE = {
    "suiteId": "EXAMPLE-SITE-001",
    "title": "Example Site QA Suite",
    "description": "100+ scenarios 모음",
    "analysisContext": {
        "analysisJobId": "example-job",
        "siteName": "EXAMPLE",
        "rootHost": "www.example.com",
        "pageGroups": [{"group": "home", "count": 1}]
    },
    "environment": {
        "baseURL": "https://www.example.com",
        "locale": "ko-KR",
        "viewport": {"width": 1920, "height": 1080}
    },
    "defaults": {
        "executionPolicy": {
            "stopOnFailure": False, "maxStepRetries": 1,
            "timeoutMs": 15000, "expectTimeoutMs": 5000,
            "captureOnFailure": True, "captureOnSuccess": False
        },
        "safety": {
            "allowExternalNavigation": False, "allowFileUpload": False,
            "allowDestructiveAction": False, "allowSensitiveAuthAction": False
        }
    },
    "scenarios": [SCENARIO_EXAMPLE_1, SCENARIO_EXAMPLE_2],
    "reasoning": "Suite-level reasoning here."
}


def build_user_prompt(site: str, augmentation: dict, site_summary: dict, analysis: dict) -> str:
    parts = []
    parts.append("[CONTRACT]\n"
        "# Step types (12): goto, fill, click, expect, capture, scroll, scrollToElement, "
        "waitFor, select, check, uncheck, press\n"
        "# Matchers (13): toHaveURL, toContainURL, toBeVisible, toBeHidden, toHaveText, "
        "toContainText, toHaveValue, toHaveAttribute, toHaveCountGreaterThan, "
        "toChangeFromStored, textOrAriaStateChanged, toHaveScrollYLessThanOrEqual, "
        "toSatisfyAny\n"
        "# Capture kinds (10): text, innerText, textContent, value, attribute, aria, "
        "screenshot, visible, url, scrollY\n"
        "# Signals (8): urlChanged, urlChangedOptional, networkRequest, domChanged, "
        "domChangedOptional, scrollChanged, elementVisible, popupUrlContains\n"
        "# Variables: ${data.X} (scenario.data); ${captured.X}; ${credential.X} (forbidden in training)\n"
        "# Suite fields: suiteId, title, description, analysisContext, environment, defaults, scenarios\n"
        "# Scenario fields: scenarioId, title, category, priority(P0..P3), tags, data, preconditions, steps, reasoning\n"
    )
    parts.append("\n[STRUCTURE-RULES] — 매우 중요. 다음 정확한 필드 구조 사용:\n"
        "- step 의 모든 type 은 string 'goto'|'fill'|'click'|... \n"
        "- step 의 element 참조는 항상 `targetRef: {nodeId: ...}` (NOT `target`)\n"
        "- step type='expect' 는 반드시 `assertion: {matcher: ..., targetRef?: ..., value?: ...}` nested 객체\n"
        "  (matcher 를 step level 에 직접 두지 말 것)\n"
        "- step type='waitFor' 는 반드시 `waitFor: {kind: 'visible'|'hidden'|'attached'|'detached'}` + `targetRef`\n"
        "  (waitFor 의 signal 은 별도 — step.expectedSignals[] 배열에 별도 객체로 표현)\n"
        "- step type='capture' 는 반드시 `capture: {kind: ..., saveAs?: ..., attributeName?: ...}`\n"
        "- step type='fill' 는 `input: {valueTemplate: '${data.X}'}` + `targetRef`\n"
        "- step type='scroll' 는 `scroll: {direction: 'up'|'down'|...}`\n"
        "- step type='press' 는 `key: 'Enter'|'Tab'|...` + `targetRef`\n"
        "- click/fill/select 등 action step 은 `expectedSignals: [{type: ..., required: true}]` 배열로 부수 효과 표시\n"
        "- 모든 step 은 `stepId, type, name, timeoutMs` 필수\n"
        "- preconditions 의 모든 항목도 step 과 동일 구조 (type 필수)\n"
        "- nodeId 는 `pNNN_<host>_<path>:node-<id>` 형식 정확히 (analysis 의 qualifiedNodeId 그대로)\n"
    )
    parts.append("\n[STRUCTURE-EXAMPLE] — 다음 suite 의 정확한 JSON 형식·필드명·중첩 구조를 그대로 따를 것:\n"
        + json.dumps(EXAMPLE_SUITE_SHAPE, ensure_ascii=False, indent=2))
    parts.append("\n[POLICY]\n" + json.dumps({
        **augmentation,
        "scenario_target_count": 120,
    }, ensure_ascii=False, indent=2))
    parts.append("\n[SITE-SUMMARY]\n" + json.dumps(site_summary, ensure_ascii=False)[:30000])
    parts.append("\n[ANALYSIS-SUMMARY]\n" + json.dumps(analysis, ensure_ascii=False)[:60000])
    parts.append(
        "\n[QUALITY-GUARDS]\n"
        "1. No vacuous matchers (toContainURL='/', count>0). Use meaningful values.\n"
        "2. fill.input.valueTemplate must be ${data.X} with scenario.data.X populated. No literal placeholders.\n"
        "3. Only use leaf elements (a/button/input/label) or role=link/button/tab/menuitem. "
        "No div/section/nav/header/footer/main/ul/ol click targets.\n"
        "4. autoScenarioEligible=true only. Skip ineligible candidates.\n"
        "5. avoid_auto_generation paths: skip entirely.\n"
        "6. popup navigation: popupUrlContains signal, not urlChanged on current page.\n"
        "7. reasoning field required per scenario (1-3 sentences).\n"
        "8. Step count: 2-12 per scenario. Avoid 3+ consecutive same step type.\n"
    )
    parts.append(
        f"\n[INSTRUCTION]\n"
        f"Generate a QA suite for site '{site}' with augmentation: "
        f"mix={augmentation['mix']}, persona={augmentation['persona']}, "
        f"perturb={augmentation.get('perturb', 'none')}. "
        f"Target 100-150 scenarios. Output ONLY the JSON suite object."
    )
    return "\n".join(parts)


def collect_eligible_nodeids(analysis: dict) -> set[str]:
    nids: set[str] = set()
    for pg in (analysis.get("pageBriefs") or analysis.get("pageSummaries") or []):
        for c in (pg.get("actionCandidates") or []):
            if c.get("autoScenarioEligible"):
                nid = c.get("qualifiedNodeId") or c.get("nodeId")
                if nid:
                    nids.add(nid)
    return nids


# ---------- Mode 1: prepare prompts ----------

def mode_prepare_prompts(args) -> None:
    plan = plan_calls(only_site=args.site, limit=args.limit)
    print(f"Planning {len(plan)} prompts")

    PROMPT_DIR.mkdir(parents=True, exist_ok=True)

    manifest_lines = ["# Teacher call manifest (codex CLI batch input)",
                      f"# Total: {len(plan)} prompts",
                      "# Format: <site> <aug_id> <tier>",
                      ""]
    skipped_no_input = 0
    written = 0
    for c in plan:
        site_src = CLEAN_DATA_DIR / c.site if (CLEAN_DATA_DIR / c.site).exists() else RAW_DATA_DIR / c.site
        if not site_src.exists() or not (site_src / "site-summary.json").exists():
            skipped_no_input += 1
            continue
        try:
            ss, asum = build_compact_input(site_src)
        except Exception:
            skipped_no_input += 1
            continue
        user_prompt = build_user_prompt(c.site, c.augmentation, ss, asum)
        combined = SYSTEM_TEXT + "\n\n---\n\n" + user_prompt

        out_path = PROMPT_DIR / c.site / f"{c.aug_id}.md"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(combined, encoding="utf-8")
        manifest_lines.append(f"{c.site}\t{c.aug_id}\t{c.tier}")
        written += 1

    manifest_path = PROMPT_DIR / "_manifest.tsv"
    manifest_path.write_text("\n".join(manifest_lines), encoding="utf-8")

    print(f"Written {written} prompt files to {PROMPT_DIR}")
    if skipped_no_input:
        print(f"  Skipped {skipped_no_input} (no input data)")
    print(f"Manifest: {manifest_path}")
    print(f"\nSample prompt size:")
    sample = next(PROMPT_DIR.rglob("*.md"), None)
    if sample:
        sz = sample.stat().st_size
        print(f"  {sample.relative_to(V3_ROOT)}: {sz:,} chars (~{sz//3:,} tokens)")


# ---------- Mode 2: collect responses ----------

# Codex CLI output structure:
#   OpenAI Codex v...
#   ...
#   user
#   <echoed prompt>
#
#   codex
#   <actual response>
#   tokens used
#   <number>
#   <response repeated>
#
# Strategy: find first '\ncodex\n' marker, then read until '\ntokens used' (if present)
# or end-of-text. If no 'codex' marker found, assume the file is already pure response.

CODEX_RESPONSE_RE = re.compile(r"(?:^|\n)codex\s*\n(.*?)(?:\ntokens used|\Z)", re.DOTALL)


def extract_response_text(raw: str) -> str:
    raw = raw.strip()
    if not raw:
        return ""
    m = CODEX_RESPONSE_RE.search(raw)
    if m:
        return m.group(1).strip()
    return raw


def extract_json_object(text: str) -> Optional[str]:
    """Extract first balanced JSON object from text (handles markdown fences)."""
    if not text:
        return None
    t = text.strip()
    if t.startswith("```"):
        # markdown fence
        end = t.find("```", 3)
        if end > 0:
            body = t[3:end]
            if body.startswith("json"):
                body = body[4:]
            return body.strip()
    # Find first '{' and balance braces (respecting strings)
    start = t.find("{")
    if start < 0:
        return None
    depth = 0
    in_str = False
    escape = False
    for i in range(start, len(t)):
        ch = t[i]
        if in_str:
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == '"':
                in_str = False
        else:
            if ch == '"':
                in_str = True
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    return t[start:i + 1]
    return None


def validate_suite(suite: dict, eligible_nids: set[str], schema: dict) -> tuple[bool, list[str]]:
    errors: list[str] = []
    if not isinstance(suite, dict):
        return False, ["root_not_dict"]
    for k in ("suiteId", "scenarios", "environment", "defaults"):
        if k not in suite:
            errors.append(f"missing_{k}")
    step_types = set(schema["definitions"]["step"]["properties"]["type"]["enum"])
    matchers = set(schema["definitions"]["assertion"]["properties"]["matcher"]["enum"])
    signals = set(schema["definitions"]["signal"]["properties"]["type"]["enum"])
    cap_kinds = set(schema["definitions"]["capture"]["properties"]["kind"]["enum"])
    scns = suite.get("scenarios") or []
    if not scns:
        errors.append("no_scenarios")
        return False, errors
    for scn in scns:
        sid = scn.get("scenarioId", "?")
        for st in (scn.get("preconditions") or []) + (scn.get("steps") or []):
            t = st.get("type")
            if t not in step_types:
                errors.append(f"{sid}:bad_step_type:{t!r}")
            if t == "expect":
                m = (st.get("assertion") or {}).get("matcher")
                if m not in matchers:
                    errors.append(f"{sid}:bad_matcher:{m!r}")
            if t == "capture":
                k = (st.get("capture") or {}).get("kind")
                if k not in cap_kinds:
                    errors.append(f"{sid}:bad_capture_kind:{k!r}")
            for sig in (st.get("expectedSignals") or []):
                stype = sig.get("type")
                if stype not in signals:
                    errors.append(f"{sid}:bad_signal:{stype!r}")
            ref = st.get("targetRef") or {}
            nid = ref.get("nodeId")
            if nid and eligible_nids and nid not in eligible_nids:
                errors.append(f"{sid}:nodeId_not_eligible:{nid}")
    return len(errors) == 0, errors[:20]


def mode_collect_responses(args) -> None:
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    plan = plan_calls(only_site=args.site, limit=args.limit)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    REJECTED_DIR.mkdir(parents=True, exist_ok=True)

    n_ok = n_rejected = n_missing = n_parse_fail = 0
    for c in plan:
        # Look for response files (preferred: .clean.txt from --output-last-message)
        candidates = [
            RESPONSE_DIR / c.site / f"{c.aug_id}.clean.txt",  # codex --output-last-message (clean)
            RESPONSE_DIR / c.site / f"{c.aug_id}.raw.txt",    # codex stdout (with banner)
            RESPONSE_DIR / c.site / f"{c.aug_id}.json",       # manual paste pure JSON
            RESPONSE_DIR / c.site / f"{c.aug_id}.txt",
        ]
        resp_file = next((p for p in candidates if p.exists()), None)
        if not resp_file:
            n_missing += 1
            continue

        raw = resp_file.read_text(encoding="utf-8", errors="ignore")
        response_text = extract_response_text(raw)
        json_str = extract_json_object(response_text)
        if not json_str:
            n_parse_fail += 1
            print(f"  [parse_fail] {c.site}/{c.aug_id}: no JSON object found in response")
            continue
        try:
            suite = json.loads(json_str)
        except Exception as e:
            n_parse_fail += 1
            print(f"  [parse_fail] {c.site}/{c.aug_id}: {e}")
            continue

        # Validate
        site_src = CLEAN_DATA_DIR / c.site if (CLEAN_DATA_DIR / c.site).exists() else RAW_DATA_DIR / c.site
        try:
            _, analysis = build_compact_input(site_src)
        except Exception:
            analysis = {}
        eligible = collect_eligible_nodeids(analysis)
        ok, errors = validate_suite(suite, eligible, schema)

        target_root = OUTPUT_DIR if ok else REJECTED_DIR
        out_path = target_root / c.site / f"{c.aug_id}.json"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps({
            "site": c.site,
            "aug_id": c.aug_id,
            "augmentation": c.augmentation,
            "tier": c.tier,
            "valid": ok,
            "errors": errors,
            "source_file": str(resp_file.relative_to(V3_ROOT)),
            "n_scenarios": len(suite.get("scenarios") or []),
            "suite": suite,
        }, ensure_ascii=False, indent=2), encoding="utf-8")
        if ok:
            n_ok += 1
            print(f"  [ok]       {c.site}/{c.aug_id}: {len(suite.get('scenarios') or [])} scenarios")
        else:
            n_rejected += 1
            print(f"  [rejected] {c.site}/{c.aug_id}: {errors[:3]}")

    print(f"\nSummary: {n_ok} ok, {n_rejected} rejected, {n_parse_fail} parse_fail, {n_missing} missing")


# ---------- main ----------

def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="mode", required=True)

    p1 = sub.add_parser("prepare-prompts", help="Generate prompt files (no API calls)")
    p1.add_argument("--limit", type=int, help="Limit total prompts (smoke testing)")
    p1.add_argument("--site", help="Only one site")

    p2 = sub.add_parser("collect-responses", help="Validate user-supplied responses")
    p2.add_argument("--limit", type=int)
    p2.add_argument("--site")

    p3 = sub.add_parser("plan", help="Print call plan without writing files")
    p3.add_argument("--limit", type=int)
    p3.add_argument("--site")

    args = parser.parse_args()

    if args.mode == "prepare-prompts":
        mode_prepare_prompts(args)
    elif args.mode == "collect-responses":
        mode_collect_responses(args)
    elif args.mode == "plan":
        plan = plan_calls(only_site=args.site, limit=args.limit)
        print(f"Total calls planned: {len(plan)}")
        from collections import Counter
        by_tier = Counter(c.tier for c in plan)
        for t, n in by_tier.most_common():
            print(f"  {t}: {n}")


if __name__ == "__main__":
    main()
