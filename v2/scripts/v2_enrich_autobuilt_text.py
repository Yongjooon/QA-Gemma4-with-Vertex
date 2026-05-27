#!/usr/bin/env python3
"""Fix 2: Auto-built Claude 시나리오의 title/description/reasoning을 페이지 컨텍스트로 enrich.

Auto-builder 산출물은 description이 generic ("/의 h1(node-39), login(node-9)이 회귀 가시한지 검증").
같은 site/aug_id의 teacher_inputs에서 page brief의 nodeId→text 매핑을 가져와
인용 가능한 텍스트로 inline + reasoning에 페이지 컨텍스트 헤더 추가.

Manual quality (avg reasoning ≥ 100 chars) 파일은 이미 specific 하므로
augmentation 메타만 보강하고 본문은 보존.

입력:  v2/data/teacher_outputs/claude/{site}/aug{NNN}.json
       v2/data/teacher_inputs/{site}/aug{NNN}.json (nodeId 매핑 소스)
       v2/data/services/{site}/site-summary.json (사이트 컨텍스트)
출력:  v2/data/teacher_outputs_enriched/claude/{site}/aug{NNN}.json

기존 데이터는 그대로.
"""
from __future__ import annotations

import json
import re
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "v2" / "data" / "teacher_outputs" / "claude"
DST = ROOT / "v2" / "data" / "teacher_outputs_enriched" / "claude"
INPUTS = ROOT / "v2" / "data" / "teacher_inputs"
SERVICES = ROOT / "v2" / "data" / "services"
ENRICHMENT_VERSION = "claude_textenrich_v1"

# manual 티어 보존 기준 (training_manifest.py 와 동일)
MANUAL_REASONING_THRESHOLD = 100


def fix_mojibake(s: str) -> str:
    if not s:
        return s
    if any(c in s for c in "æíëçãõüÃÂ"):
        try:
            return s.encode("latin-1").decode("utf-8")
        except Exception:
            return s
    return s


def build_node_index(aug_input: dict) -> dict[str, dict]:
    """teacher_input 의 모든 페이지 brief 에서 qualifiedNodeId → element/assertion 메타 매핑."""
    index: dict[str, dict] = {}
    summary = aug_input.get("analysis_summary") or {}
    for pb in summary.get("pageBriefs") or []:
        page_name = pb.get("artifactSafeName", "")
        page_path = pb.get("normalizedPath", "") or pb.get("url", "")
        page_title = fix_mojibake(pb.get("title") or "")
        for e in pb.get("elements") or []:
            nid = e.get("nodeId") or ""
            if not nid:
                continue
            index[nid] = {
                "text": fix_mojibake(e.get("text") or "")[:80],
                "category": e.get("category"),
                "importance": e.get("importance"),
                "purpose": e.get("purpose"),
                "page": page_name,
                "page_path": page_path,
                "page_title": page_title,
            }
        for a in pb.get("assertionTargets") or []:
            nid = a.get("nodeId") or ""
            if not nid:
                continue
            # element 가 우선, 중복 시 assertion 메타로 보강
            existing = index.get(nid, {})
            existing.update({
                "text": existing.get("text") or fix_mojibake(a.get("text") or "")[:80],
                "category": existing.get("category") or a.get("category"),
                "tag": a.get("tag"),
                "page": existing.get("page") or page_name,
                "page_path": existing.get("page_path") or page_path,
                "page_title": existing.get("page_title") or page_title,
            })
            index[nid] = existing
    return index


def page_index_for_site(aug_input: dict) -> dict[str, dict]:
    """page artifactSafeName → {url, normalizedPath, title, h1_text, n_elements, n_actions}."""
    summary = aug_input.get("analysis_summary") or {}
    out: dict[str, dict] = {}
    for pb in summary.get("pageBriefs") or []:
        name = pb.get("artifactSafeName") or ""
        if not name:
            continue
        elems = pb.get("elements") or []
        asserts = pb.get("assertionTargets") or []
        h1 = next(
            (fix_mojibake(a.get("text") or "")[:60]
             for a in asserts
             if a.get("category") == "heading" and a.get("text")),
            "",
        )
        action_cats = Counter(
            e.get("category") for e in elems
            if e.get("category") in ("login", "search", "form", "button", "nav", "input")
        )
        out[name] = {
            "url": pb.get("url"),
            "path": pb.get("normalizedPath"),
            "title": fix_mojibake(pb.get("title") or "")[:60],
            "h1": h1,
            "n_elements": len(elems),
            "n_actions": sum(action_cats.values()),
            "action_summary": dict(action_cats),
        }
    return out


# ─── nodeId 인용문 작성 ───────────────────────────

NODE_REF_RE = re.compile(r"node-(\d+)")
QNODE_REF_RE = re.compile(r"\(node-(\d+)\)|\bnode-(\d+)\b")


def quote_node(nid: str, info: dict) -> str:
    """nodeId 메타로부터 'node-XX (text · category)' 형태로 인용."""
    short = nid.split(":")[-1] if ":" in nid else nid
    text = info.get("text") or ""
    cat = info.get("category") or ""
    if text:
        return f"{short} '{text}'"
    return f"{short} ({cat})" if cat else short


def collect_scenario_nodes(scn: dict) -> list[tuple[str, dict | None]]:
    """시나리오 step 들이 참조한 (qualifiedNodeId, info) 순서대로."""
    seen: set[str] = set()
    out: list[tuple[str, dict | None]] = []

    def walk(o, idx):
        if isinstance(o, dict):
            if "nodeId" in o and isinstance(o["nodeId"], str):
                qnid = o["nodeId"]
                if qnid not in seen:
                    seen.add(qnid)
                    out.append((qnid, idx.get(qnid)))
            for v in o.values():
                walk(v, idx)
        elif isinstance(o, list):
            for v in o:
                walk(v, idx)
    return out  # placeholder


def collect_scenario_nodes_with_index(scn: dict, index: dict[str, dict]) -> list[tuple[str, dict | None]]:
    seen: set[str] = set()
    out: list[tuple[str, dict | None]] = []

    def walk(o):
        if isinstance(o, dict):
            if "nodeId" in o and isinstance(o["nodeId"], str):
                qnid = o["nodeId"]
                if qnid not in seen:
                    seen.add(qnid)
                    out.append((qnid, index.get(qnid)))
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(scn.get("steps") or [])
    return out


def detect_archetype(steps: list[dict]) -> str:
    if not steps:
        return "unknown"
    types = [s.get("type") for s in steps]
    has_signals = any(s.get("expectedSignals") for s in steps)
    has_capture = "capture" in types
    has_fill = "fill" in types
    has_click = "click" in types
    if has_fill and has_click:
        return "form_submit_flow"
    if has_capture and any(
        s.get("assertion", {}).get("matcher") == "toChangeFromStored"
        for s in steps
    ):
        return "capture_compare_flow"
    if has_capture:
        return "capture_only"
    if has_click and has_signals:
        return "interaction_with_signal"
    if "scroll" in types or "scrollToElement" in types:
        return "scroll_flow"
    if "waitFor" in types and "expect" in types:
        return "wait_then_assert"
    if Counter(types).get("expect", 0) >= 3:
        return "multi_assertion_bundle"
    return f"composite_{len(steps)}_steps"


# ─── 시나리오 단위 enrich ─────────────────────────

def enrich_description(desc: str, scn_nodes: list[tuple[str, dict | None]]) -> str:
    """description 안의 'node-XX' 표기를 'node-XX 'text''로 inline."""
    if not desc:
        return desc
    desc = fix_mojibake(desc)

    # qnid 또는 short id 모두 수용. short 매칭 시 scn_nodes 의 첫번째 매칭 사용.
    short_to_info: dict[str, dict] = {}
    for qnid, info in scn_nodes:
        short = qnid.split(":")[-1] if ":" in qnid else qnid
        short_to_info.setdefault(short, info or {})

    def repl(m):
        full = m.group(0)            # 'node-39'
        nid = "node-" + m.group(1)    # 'node-39'
        info = short_to_info.get(nid, {})
        text = info.get("text")
        if text:
            return f"{nid} '{text}'"
        cat = info.get("category")
        if cat:
            return f"{nid}({cat})"
        return full

    enriched = NODE_REF_RE.sub(repl, desc)
    return enriched


def enrich_title(title: str, scn: dict, page_meta: dict | None) -> str:
    """title 앞에 페이지 핵심 텍스트(h1 등) prefix 추가, 너무 generic 한 경우만."""
    if not title:
        return title
    title = fix_mojibake(title)
    # 이미 충분한 specificity (40자 이상 또는 한글 텍스트가 충분히 들어있음) 이면 건드리지 않음
    if len(title) >= 40:
        return title
    # generic prefix 패턴: '<site> / <text>' 또는 '<site> 사이트의' 같은 경우
    if page_meta:
        h1 = page_meta.get("h1") or page_meta.get("title") or ""
        path = page_meta.get("path") or ""
        if h1 and h1 not in title and len(h1) <= 30:
            # 'wooribank / 핵심 표면 회귀' → 'wooribank /(인터넷뱅킹) — 핵심 표면 회귀'
            sep = " — " if " — " in title else " / "
            parts = title.split(sep, 1)
            if len(parts) == 2:
                head, tail = parts
                return f"{head} ('{h1}'){sep}{tail}"
            return f"{title} — '{h1}'"
    return title


def synthesize_full_reasoning(
    scn: dict, record: dict, scn_nodes: list[tuple[str, dict | None]],
    page_meta: dict | None, all_pages: dict[str, dict],
) -> str:
    aug = record.get("augmentation") or {}
    site = record.get("site") or ""
    cat = scn.get("category") or "regression"
    pri = scn.get("priority") or "P1"
    title = (scn.get("title") or "").strip()
    desc = (scn.get("description") or "").strip()
    tags = scn.get("tags") or []
    steps = scn.get("steps") or []
    archetype = detect_archetype(steps)
    type_counts = Counter(s.get("type") for s in steps)
    matchers = sorted({
        s.get("assertion", {}).get("matcher")
        for s in steps if s.get("type") == "expect"
    } - {None, ""})
    pages = sorted({qnid.split(":")[0] for qnid, _ in scn_nodes if ":" in qnid})

    feature_tags = [t for t in tags if t not in {"@p0", "@p1", "@p2", "@P0", "@P1", "@P2"}]

    parts = []
    parts.append(
        f"augmentation: mix={aug.get('mix','-')}, persona={aug.get('suggested_persona','-')}, "
        f"priority_focus={aug.get('priority_focus','-')}, perturb={aug.get('perturb','none')}, "
        f"subset={aug.get('subset_size','-')} (n_pages={aug.get('n_pages','?')})."
    )
    parts.append(
        f"site={site}, category={cat}, priority={pri}, archetype={archetype}, "
        f"step_types={dict(type_counts)}"
        + (f", matchers={matchers}" if matchers else "")
        + (f", cross_page=True ({len(pages)} pages)" if len(pages) > 1 else "")
        + "."
    )

    # 페이지 컨텍스트
    if page_meta:
        page_line = (
            f"page: {page_meta.get('path','')} '{page_meta.get('h1') or page_meta.get('title') or ''}' "
            f"(elements={page_meta.get('n_elements','?')}, actions={page_meta.get('n_actions','?')})."
        )
        parts.append(page_line)
    elif pages:
        sub = ", ".join(
            f"{p} '{(all_pages.get(p) or {}).get('h1','')}'"
            for p in pages[:3]
        )
        parts.append(f"target pages: {sub}.")

    parts.append(f"intent: {fix_mojibake(desc) or fix_mojibake(title)}")

    # node 참조 inline (최대 6개)
    if scn_nodes:
        node_quotes = [
            quote_node(qnid, info or {})
            for qnid, info in scn_nodes[:6]
        ]
        parts.append(f"step targets: {' → '.join(node_quotes)}.")

    if feature_tags:
        parts.append(f"tags: {feature_tags}.")

    return "\n".join(parts)


def needs_full_resynth(scn: dict) -> bool:
    """기존 reasoning 이 너무 짧거나 generic template 이면 전부 다시 합성."""
    r = (scn.get("reasoning") or "").strip()
    if not r:
        return True
    # auto-builder template 시그니처
    generic_phrases = [
        "auto-build", "단순 패턴 학습", "P0 추적",
        "묶음 회귀로 핵심 표면 일관성", "URL 변경 정량 검증",
    ]
    is_short = len(r) < MANUAL_REASONING_THRESHOLD
    is_generic = any(p in r for p in generic_phrases)
    return is_short or is_generic


def prepend_augmentation_to_manual(scn: dict, record: dict) -> str:
    """Manual quality reasoning 보존 + augmentation 헤더만 prepend (이미 있으면 skip)."""
    aug = record.get("augmentation") or {}
    existing = (scn.get("reasoning") or "").strip()
    header = (
        f"augmentation: mix={aug.get('mix','-')}, persona={aug.get('suggested_persona','-')}, "
        f"priority_focus={aug.get('priority_focus','-')}, perturb={aug.get('perturb','none')}."
    )
    if "augmentation:" in existing.lower():
        return existing
    return header + "\n" + existing


# ─── 파일 단위 처리 ───────────────────────────────

def enrich_file(out_record: dict, aug_input: dict) -> dict:
    node_index = build_node_index(aug_input)
    page_meta_index = page_index_for_site(aug_input)
    suite = out_record.get("suite") or {}
    scns = suite.get("scenarios") or []

    n_full = 0
    n_header = 0
    for scn in scns:
        scn_nodes = collect_scenario_nodes_with_index(scn, node_index)

        # title enrich
        first_page = next((info.get("page") for _, info in scn_nodes if info), None)
        page_meta = page_meta_index.get(first_page) if first_page else None
        scn["title"] = enrich_title(scn.get("title", ""), scn, page_meta)

        # description nodeId inline
        scn["description"] = enrich_description(scn.get("description", ""), scn_nodes)

        # reasoning
        if needs_full_resynth(scn):
            scn["reasoning"] = synthesize_full_reasoning(
                scn, out_record, scn_nodes, page_meta, page_meta_index
            )
            n_full += 1
        else:
            scn["reasoning"] = prepend_augmentation_to_manual(scn, out_record)
            n_header += 1

    out_record["enrichment"] = {
        "applied": ENRICHMENT_VERSION,
        "ts": int(time.time()),
        "scenarios_full_resynth": n_full,
        "scenarios_header_only": n_header,
    }
    return out_record


def main():
    DST.mkdir(parents=True, exist_ok=True)
    files = sorted(SRC.glob("**/*.json"))
    files = [f for f in files if "_progress" not in f.name]

    n_files = 0
    n_skipped = 0
    n_full = 0
    n_header = 0
    n_input_missing = 0
    rlen_full = []
    rlen_header = []

    for f in files:
        try:
            rec = json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            n_skipped += 1
            continue
        suite = rec.get("suite")
        if not suite or not (suite.get("scenarios") or []):
            n_skipped += 1
            continue

        site = rec.get("site")
        aug_id = rec.get("aug_id")
        in_path = INPUTS / site / f"{aug_id}.json"
        if not in_path.exists():
            n_input_missing += 1
            continue
        try:
            aug_input = json.loads(in_path.read_text(encoding="utf-8"))
        except Exception:
            n_input_missing += 1
            continue

        rec = enrich_file(rec, aug_input)

        for s in rec["suite"]["scenarios"]:
            r = s.get("reasoning") or ""
            # enrichment 분류는 record meta 에 카운트되어 있지만 길이 통계 위해 재산
            # (단순 추정: ≥250 chars면 full, 그렇지 않으면 header)
            if len(r) >= 250:
                rlen_full.append(len(r))
            else:
                rlen_header.append(len(r))

        n_full += rec["enrichment"]["scenarios_full_resynth"]
        n_header += rec["enrichment"]["scenarios_header_only"]

        rel = f.relative_to(SRC)
        out_path = DST / rel
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8")
        n_files += 1

    avg = lambda xs: (sum(xs) / len(xs)) if xs else 0
    print(f"=== Fix 2: Auto-built (Claude) text enrichment ===")
    print(f"src dir : {SRC}")
    print(f"dst dir : {DST}")
    print(f"files processed   : {n_files}")
    print(f"files skipped     : {n_skipped}")
    print(f"input missing     : {n_input_missing}")
    print(f"scenarios full re-synth : {n_full}  avg_len={avg(rlen_full):.0f}")
    print(f"scenarios header-only   : {n_header}  avg_len={avg(rlen_header):.0f}")


if __name__ == "__main__":
    main()
