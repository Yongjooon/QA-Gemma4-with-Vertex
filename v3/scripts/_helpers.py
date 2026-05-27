"""Shared scenario factory functions used across site scripts."""
import json
from pathlib import Path

RES = {"preferred": "analysisRef", "strict": False}


def n(p, node):
    return f"{p}:node-{node}"


def goto(url, sid="pre-1"):
    return {"stepId": sid, "type": "goto", "url": url, "timeoutMs": 15000, "name": "goto step"}


def waitFor(sid, t):
    return {"stepId": sid, "type": "waitFor", "targetRef": {"nodeId": t}, "waitFor": {"kind": "visible"},
            "timeoutMs": 4000, "resolution": RES, "name": "waitFor step"}


def expect_visible(sid, t):
    return {"stepId": sid, "type": "expect",
            "assertion": {"matcher": "toBeVisible", "targetRef": {"nodeId": t}},
            "timeoutMs": 5000, "name": "expect step"}


def expect_text(sid, t, v):
    return {"stepId": sid, "type": "expect",
            "assertion": {"matcher": "toContainText", "targetRef": {"nodeId": t}, "value": v},
            "timeoutMs": 5000, "name": "expect step"}


def expect_url(sid, v):
    return {"stepId": sid, "type": "expect",
            "assertion": {"matcher": "toContainURL", "value": v},
            "timeoutMs": 5000, "name": "expect step"}


def expect_attr(sid, t, a, v):
    return {"stepId": sid, "type": "expect",
            "assertion": {"matcher": "toHaveAttribute", "targetRef": {"nodeId": t},
                          "attributeName": a, "value": v},
            "timeoutMs": 5000, "name": "expect step"}


def expect_value(sid, t, v):
    return {"stepId": sid, "type": "expect",
            "assertion": {"matcher": "toHaveValue", "targetRef": {"nodeId": t}, "value": v},
            "timeoutMs": 5000, "name": "expect step"}


def click(sid, t, signal="urlChanged", required=True):
    return {"stepId": sid, "type": "click", "targetRef": {"nodeId": t},
            "expectedSignals": [{"type": signal, "required": required}],
            "timeoutMs": 5000, "resolution": RES, "name": "click step"}


def scroll_to(sid, t):
    return {"stepId": sid, "type": "scrollToElement", "targetRef": {"nodeId": t},
            "timeoutMs": 5000, "resolution": RES, "name": "scrollToElement step"}


def capture_text(sid, t, k):
    return {"stepId": sid, "type": "capture", "targetRef": {"nodeId": t},
            "capture": {"kind": "text", "saveAs": k},
            "timeoutMs": 5000, "resolution": RES, "name": "capture step"}


def capture_screenshot(sid, t, k):
    return {"stepId": sid, "type": "capture", "targetRef": {"nodeId": t},
            "capture": {"kind": "screenshot", "saveAs": k},
            "timeoutMs": 5000, "resolution": RES, "name": "capture step"}


def capture_url(sid, k):
    return {"stepId": sid, "type": "capture",
            "capture": {"kind": "url", "saveAs": k},
            "timeoutMs": 5000, "name": "capture step"}


def fill(sid, t, v):
    return {"stepId": sid, "type": "fill", "targetRef": {"nodeId": t},
            "input": {"valueTemplate": v},
            "timeoutMs": 5000, "resolution": RES, "name": "fill step"}


def press(sid, t, key):
    return {"stepId": sid, "type": "press", "targetRef": {"nodeId": t},
            "key": key, "timeoutMs": 5000, "resolution": RES, "name": "press step"}


def add(part, sc):
    part.append(sc)


def build_suite(scenarios, suite_id, title, description, reasoning, analysis_context, environment, defaults):
    return {"suiteId": suite_id, "title": title, "description": description,
            "analysisContext": analysis_context, "environment": environment, "defaults": defaults,
            "scenarios": scenarios, "reasoning": reasoning}


def write_part(data_dir, filename, suite):
    out_path = data_dir / filename
    out_path.write_text(json.dumps(suite, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"wrote {out_path} | scenarios={len(suite['scenarios'])}")


def validate_site(data_dir, files):
    """Validate that all nodeIds in the generated files exist in the analysis-summary."""
    with open(data_dir / "analysis-summary.json", "r", encoding="utf-8") as f:
        analysis = json.load(f)
    all_ids = set()
    elig_ids = set()
    for p in analysis["pageSummaries"]:
        for c in p.get("actionCandidates", []):
            all_ids.add(c["nodeId"])
            if c.get("autoScenarioEligible"):
                elig_ids.add(c["nodeId"])

    def collect(o, out):
        if isinstance(o, dict):
            if "nodeId" in o and isinstance(o["nodeId"], str):
                out.add(o["nodeId"])
            for v in o.values():
                collect(v, out)
        elif isinstance(o, list):
            for v in o:
                collect(v, out)

    total = 0
    issues = 0
    for fn in files:
        with open(data_dir / fn, "r", encoding="utf-8") as f:
            d = json.load(f)
        used = set()
        collect(d["scenarios"], used)
        invalid = used - all_ids
        not_e = used - elig_ids
        total += len(d["scenarios"])
        msg = f"  {fn}: {len(d['scenarios'])}, invalid={len(invalid)}, not_eligible={len(not_e)}"
        if invalid:
            msg += f"\n    INVALID: {list(invalid)[:5]}"
            issues += len(invalid)
        if not_e - invalid:
            msg += f"\n    NOT_ELIGIBLE: {list(not_e - invalid)[:5]}"
            issues += len(not_e - invalid)
        print(msg)
    print(f"Total: {total}, Issues: {issues}")
    return issues == 0
