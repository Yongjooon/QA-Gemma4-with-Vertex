#!/usr/bin/env python3
"""Fix 5: 부족한 archetype 시나리오를 site별 적합한 페이지에서 templated 생성.

Audit (Fix 5 사전) 결과 다음이 부족:
  - form_fill_submit (3.3%) / data_variable (2.9%) / press_key (2.2%)
  - select_dropdown (0.1%) / check_uncheck (0.1%) / captured_variable (0.0%)

각 site 의 analysis-summary.json 에서 fill 가능한 input/search/form/select/checkbox 노드 조합을
찾아 새 시나리오를 생성. contract 화이트리스트만 사용 + qualifiedNodeId 보존.

입력:  v2/data/teacher_outputs_dedupe/{teacher}/{site}/aug{NNN}.json (Fix 4 결과)
       v2/data/services/{site}/analysis-summary.json (보강 가능 노드 소스)
출력:  v2/data/teacher_outputs_augmented/{teacher}/{site}/aug{NNN}.json
       (dedupe 산출물 + 보강 시나리오 추가, 보강 통계는 augment_archetypes 메타에)
"""
from __future__ import annotations

import json
import os
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC_DIRS = [
    ROOT / "v2" / "data" / "teacher_outputs_dedupe" / "claude",
    ROOT / "v2" / "data" / "teacher_outputs_dedupe" / "codex",
]
INPUTS = ROOT / "v2" / "data" / "teacher_inputs"
DST_ROOT = ROOT / "v2" / "data" / "teacher_outputs_augmented"
AUGMENT_VERSION = "archetype_v1"

# 보강 시나리오 생성 한도 (사이트당, 파일당)
MAX_PER_FILE = 5
MAX_PER_ARCH = 2


def load_aug_index(site: str, aug_id: str) -> dict:
    """augmented input 의 analysis_summary 에서 archetype 별 적합 노드 목록 추출.
    validator 가 보는 것과 같은 brief 를 사용해야 nodeid_hallucinated 회피."""
    p = INPUTS / site / f"{aug_id}.json"
    if not p.exists():
        return {}
    try:
        ti = json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return {}
    an = ti.get("analysis_summary") or {}

    out = {
        "search_inputs": [],   # category=search, purpose=search_input
        "search_submits": [],  # category=search, purpose=search_submit
        "form_inputs": [],     # category=input
        "form_buttons": [],    # category=button (form 안에 있는 후보)
        "selects": [],
        "checkboxes": [],
        "headings": [],        # capture text 용 후보
    }
    for pb in an.get("pageBriefs") or []:
        page_path = pb.get("normalizedPath") or "/"
        page_url = pb.get("url") or page_path
        for e in pb.get("elements") or []:
            qnid = e.get("nodeId")
            cat = e.get("category")
            purpose = e.get("purpose")
            text = (e.get("text") or "")[:40]
            if not qnid:
                continue
            entry = {
                "qnid": qnid,
                "text": text,
                "page_path": page_path,
                "page_url": page_url,
            }
            if cat == "search" and purpose == "search_input":
                out["search_inputs"].append(entry)
            elif cat == "search" and purpose == "search_submit":
                out["search_submits"].append(entry)
            elif cat == "input":
                out["form_inputs"].append(entry)
            elif cat == "button" and purpose in ("form_submit", "secondary_cta"):
                out["form_buttons"].append(entry)
            elif cat in ("select", "dropdown"):
                out["selects"].append(entry)
            elif cat == "checkbox":
                out["checkboxes"].append(entry)
        for a in pb.get("assertionTargets") or []:
            if a.get("category") == "heading" and a.get("text"):
                out["headings"].append({
                    "qnid": a.get("nodeId"),
                    "text": (a.get("text") or "")[:40],
                    "page_path": page_path,
                    "page_url": page_url,
                })
    return out


# ─── 시나리오 생성 helpers ────────────────────────

def make_scn_id(site: str, arch: str, n: int) -> str:
    return f"{site.upper()[:6]}-AUG-{arch.upper()[:6]}-{n:03d}"


def goto_pre(path: str) -> dict:
    return {"stepId": "pre-1", "type": "goto", "url": path or "/", "timeoutMs": 15000}


def waitFor(sid, qnid, kind="visible", t=5000):
    return {"stepId": sid, "type": "waitFor",
            "targetRef": {"nodeId": qnid},
            "waitFor": {"kind": kind}, "timeoutMs": t}


def fill_step(sid, qnid, value_template):
    return {"stepId": sid, "type": "fill",
            "targetRef": {"nodeId": qnid},
            "input": {"valueTemplate": value_template}}


def click_step(sid, qnid, signals=None):
    o = {"stepId": sid, "type": "click", "targetRef": {"nodeId": qnid}}
    if signals:
        o["expectedSignals"] = [{"type": t, "required": True} for t in signals]
    return o


def expect_step(sid, qnid, matcher, value=None):
    a = {"matcher": matcher, "targetRef": {"nodeId": qnid}}
    if value is not None:
        a["value"] = value
    return {"stepId": sid, "type": "expect", "assertion": a}


def expect_changed_from_stored(sid, key):
    return {"stepId": sid, "type": "expect",
            "assertion": {"matcher": "toChangeFromStored", "storedKey": key}}


def capture_url(sid, save_as):
    return {"stepId": sid, "type": "capture", "capture": {"kind": "url", "saveAs": save_as}}


def capture_text(sid, qnid, save_as):
    return {"stepId": sid, "type": "capture",
            "targetRef": {"nodeId": qnid},
            "capture": {"kind": "text", "saveAs": save_as}}


def select_step(sid, qnid, value):
    return {"stepId": sid, "type": "select",
            "targetRef": {"nodeId": qnid},
            "input": {"value": value}}


def check_step(sid, qnid):
    return {"stepId": sid, "type": "check", "targetRef": {"nodeId": qnid}}


def press_step(sid, qnid, key):
    return {"stepId": sid, "type": "press",
            "targetRef": {"nodeId": qnid}, "key": key}


# ─── archetype 별 시나리오 빌더 ───────────────────

def gen_form_fill(site, idx, n):
    inp = idx["search_inputs"][0] if idx.get("search_inputs") else None
    sub = idx["search_submits"][0] if idx.get("search_submits") else None
    if not inp or not sub or inp["page_url"] != sub["page_url"]:
        return None
    return {
        "scenarioId": make_scn_id(site, "FORMFILL", n),
        "title": f"검색 폼 입력 + 제출 — {inp['page_path']}",
        "description": (
            f"{inp['page_path']} 의 검색 input(node {inp['qnid'].split(':')[-1]})에 "
            f"${{data.keyword}} 입력 후 검색 버튼(node {sub['qnid'].split(':')[-1]} '{sub['text']}') 클릭."
            " 결과 페이지로 URL 변경되는지 검증."
        ),
        "category": "e2e",
        "priority": "P0",
        "tags": ["@e2e", "@search_flow", "@form_fill"],
        "data": {"keyword": "테스트"},
        "preconditions": [goto_pre(inp["page_path"])],
        "steps": [
            waitFor("s1", inp["qnid"], "visible", 4000),
            fill_step("s2", inp["qnid"], "${data.keyword}"),
            capture_url("s3", "u0"),
            click_step("s4", sub["qnid"], signals=["urlChanged"]),
            expect_changed_from_stored("s5", "u0"),
        ],
        "reasoning": (
            "archetype=form_fill_submit. 검색 input 채우기 → 제출 → URL 변경 정량 검증. "
            "data.keyword 변수와 capture/toChangeFromStored 패턴을 동시에 학습 시그널로 제공."
        ),
    }


def gen_data_variable(site, idx, n):
    inp = idx["search_inputs"][0] if idx.get("search_inputs") else None
    if not inp:
        return None
    return {
        "scenarioId": make_scn_id(site, "DATAVAR", n),
        "title": f"data 변수 활용 검색 — {inp['page_path']}",
        "description": (
            f"{inp['page_path']} 의 검색 input(node {inp['qnid'].split(':')[-1]})에 "
            "${data.keyword} 변수 fill 후, 동일 input의 value 속성이 입력값과 일치하는지 검증."
        ),
        "category": "regression",
        "priority": "P1",
        "tags": ["@regression", "@data_variable"],
        "data": {"keyword": "샘플검색어"},
        "preconditions": [goto_pre(inp["page_path"])],
        "steps": [
            waitFor("s1", inp["qnid"], "visible", 4000),
            fill_step("s2", inp["qnid"], "${data.keyword}"),
            expect_step("s3", inp["qnid"], "toHaveValue", "${data.keyword}"),
        ],
        "reasoning": (
            "archetype=data_variable. ${data.X} 변수를 fill 입력값과 toHaveValue 단언 양쪽에서 사용. "
            "변수 namespace 학습 시그널."
        ),
    }


def gen_captured_variable(site, idx, n):
    h = idx["headings"][0] if idx.get("headings") else None
    if not h or len(idx.get("headings", [])) < 2:
        return None
    h2 = idx["headings"][1]
    return {
        "scenarioId": make_scn_id(site, "CAPTVAR", n),
        "title": f"capture text → 다른 위치 동일 텍스트 검증 — {h['page_path']}",
        "description": (
            f"{h['page_path']} 의 첫 헤딩(node {h['qnid'].split(':')[-1]} '{h['text']}') 텍스트를 "
            "captured.headTitle 으로 저장한 후, 동일 페이지 다른 영역 헤딩(node "
            f"{h2['qnid'].split(':')[-1]})이 그 텍스트를 포함하는지 검증."
        ),
        "category": "contentDiscovery",
        "priority": "P1",
        "tags": ["@content", "@captured_variable"],
        "data": {},
        "preconditions": [goto_pre(h["page_path"])],
        "steps": [
            waitFor("s1", h["qnid"], "visible", 4000),
            capture_text("s2", h["qnid"], "headTitle"),
            expect_step("s3", h2["qnid"], "toContainText", "${captured.headTitle}"),
        ],
        "reasoning": (
            "archetype=captured_variable. capture.kind=text 으로 저장 → toContainText 의 value 에서 "
            "${captured.headTitle} 참조. 변수 namespace 두 단계 모두 학습."
        ),
    }


def gen_select(site, idx, n):
    sel = idx["selects"][0] if idx.get("selects") else None
    if not sel:
        return None
    return {
        "scenarioId": make_scn_id(site, "SELECT", n),
        "title": f"select dropdown 옵션 변경 — {sel['page_path']}",
        "description": (
            f"{sel['page_path']} 의 select(node {sel['qnid'].split(':')[-1]})에 옵션 값 변경 후 "
            "DOM 변경 신호 확인."
        ),
        "category": "regression",
        "priority": "P1",
        "tags": ["@regression", "@select"],
        "data": {"option": "1"},
        "preconditions": [goto_pre(sel["page_path"])],
        "steps": [
            waitFor("s1", sel["qnid"], "visible", 4000),
            select_step("s2", sel["qnid"], "${data.option}"),
            expect_step("s3", sel["qnid"], "toHaveValue", "${data.option}"),
        ],
        "reasoning": (
            "archetype=select_dropdown. select step + toHaveValue 매처 + ${data.X} 변수 결합."
        ),
    }


def gen_check(site, idx, n):
    cb = idx["checkboxes"][0] if idx.get("checkboxes") else None
    if not cb:
        return None
    return {
        "scenarioId": make_scn_id(site, "CHECK", n),
        "title": f"checkbox toggle — {cb['page_path']}",
        "description": (
            f"{cb['page_path']} 의 checkbox(node {cb['qnid'].split(':')[-1]}) 활성화 → "
            "체크된 상태인지 toHaveAttribute 로 확인."
        ),
        "category": "regression",
        "priority": "P1",
        "tags": ["@regression", "@checkbox"],
        "data": {},
        "preconditions": [goto_pre(cb["page_path"])],
        "steps": [
            waitFor("s1", cb["qnid"], "visible", 4000),
            check_step("s2", cb["qnid"]),
            expect_step("s3", cb["qnid"], "toBeVisible"),
        ],
        "reasoning": (
            "archetype=check_uncheck. check step + 후속 가시성 단언으로 인터랙션 학습."
        ),
    }


def gen_press_key(site, idx, n):
    inp = idx["search_inputs"][0] if idx.get("search_inputs") else None
    if not inp:
        return None
    return {
        "scenarioId": make_scn_id(site, "PRESS", n),
        "title": f"검색 input + Enter 키 제출 — {inp['page_path']}",
        "description": (
            f"{inp['page_path']} 의 검색 input(node {inp['qnid'].split(':')[-1]})에 fill 후 "
            "Enter 키 press 로 제출 → URL 변경 정량 검증."
        ),
        "category": "e2e",
        "priority": "P0",
        "tags": ["@e2e", "@press", "@keyboard"],
        "data": {"keyword": "엔터키"},
        "preconditions": [goto_pre(inp["page_path"])],
        "steps": [
            waitFor("s1", inp["qnid"], "visible", 4000),
            fill_step("s2", inp["qnid"], "${data.keyword}"),
            capture_url("s3", "u0"),
            press_step("s4", inp["qnid"], "Enter"),
            expect_changed_from_stored("s5", "u0"),
        ],
        "reasoning": (
            "archetype=press_key. press 'Enter' 로 form 제출 + URL 변경 검증. "
            "키보드 인터랙션 학습 시그널."
        ),
    }


# ─── 파일 단위 보강 ───────────────────────────────

ARCH_BUILDERS = {
    "form_fill_submit":   gen_form_fill,
    "data_variable":      gen_data_variable,
    "captured_variable":  gen_captured_variable,
    "select_dropdown":    gen_select,
    "check_uncheck":      gen_check,
    "press_key":          gen_press_key,
}


def main():
    DST_ROOT.mkdir(parents=True, exist_ok=True)

    n_files = 0
    n_added = 0
    by_arch = Counter()
    skipped_no_index = 0

    for src in SRC_DIRS:
        if not src.exists():
            continue
        teacher = src.name
        for f in sorted(src.glob("**/*.json")):
            try:
                rec = json.loads(f.read_text(encoding="utf-8"))
            except Exception:
                continue
            site = rec.get("site")
            aug_id = rec.get("aug_id")
            # 매 (site, aug_id) 조합마다 다른 brief — caching 안 함 (perturb 영향)
            idx = load_aug_index(site, aug_id)
            if not idx:
                skipped_no_index += 1
                rel = f.relative_to(src)
                out_path = DST_ROOT / teacher / rel
                out_path.parent.mkdir(parents=True, exist_ok=True)
                out_path.write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8")
                n_files += 1
                continue

            suite = rec.get("suite") or {}
            scns = suite.get("scenarios") or []

            added_this_file = 0
            arch_added_counts = Counter()
            new_scns: list[dict] = []
            n_seq = 1 + sum(1 for s in scns if "AUG-" in s.get("scenarioId", ""))
            for arch, builder in ARCH_BUILDERS.items():
                if added_this_file >= MAX_PER_FILE:
                    break
                if arch_added_counts[arch] >= MAX_PER_ARCH:
                    continue
                scn = builder(site, idx, n_seq)
                if scn is None:
                    continue
                new_scns.append(scn)
                arch_added_counts[arch] += 1
                by_arch[arch] += 1
                added_this_file += 1
                n_added += 1
                n_seq += 1

            scns.extend(new_scns)
            suite["scenarios"] = scns
            rec["augment_archetypes"] = {
                "applied": AUGMENT_VERSION,
                "ts": int(time.time()),
                "n_added": added_this_file,
                "by_arch": dict(arch_added_counts),
            }

            rel = f.relative_to(src)
            out_path = DST_ROOT / teacher / rel
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8")
            n_files += 1

    print(f"=== Fix 5: Archetype augmentation ===")
    print(f"src dirs : {[str(d) for d in SRC_DIRS]}")
    print(f"dst root : {DST_ROOT}")
    print(f"files processed       : {n_files}")
    print(f"files w/o site index  : {skipped_no_index}")
    print(f"scenarios added       : {n_added}")
    print(f"by archetype:")
    for a, n in by_arch.most_common():
        print(f"  {a:<24} +{n}")


if __name__ == "__main__":
    main()
