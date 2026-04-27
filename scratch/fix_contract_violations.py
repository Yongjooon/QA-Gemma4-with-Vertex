"""
QA Execution Contract 위반 수정기.

수정 항목:
1. capture.kind == "html" → 해당 step 제거
2. expectedSignals 에서 type == "navigationComplete" 항목 제거
3. capture 의 "attribute" 키 → "attributeName" 으로 변경
4. type=="select" 의 "select" 객체 → "input" 객체로 변경
"""
from __future__ import annotations
import json
from pathlib import Path

SCRATCH = Path(r"c:/Users/SSAFY/Documents/A101 테스트/vertex_Gemma4/scratch")
SITES = ["toss", "zigbang", "sendbird", "baemin", "dunamu", "daangn",
         "moloco", "yanolja", "line", "kakao", "naver"]


def fix_step(step: dict) -> dict | None:
    """Return modified step, or None if step should be dropped."""
    # 1. drop html capture steps
    if step.get("type") == "capture":
        cap = step.get("capture", {})
        if cap.get("kind") == "html":
            return None
        # 3. attribute → attributeName
        if cap.get("kind") == "attribute" and "attribute" in cap:
            cap["attributeName"] = cap.pop("attribute")
            step["capture"] = cap

    # 2. remove navigationComplete signals
    if "expectedSignals" in step and isinstance(step["expectedSignals"], list):
        step["expectedSignals"] = [
            s for s in step["expectedSignals"]
            if s.get("type") != "navigationComplete"
        ]
        if not step["expectedSignals"]:
            del step["expectedSignals"]

    # 4. type=select : "select" → "input"
    if step.get("type") == "select" and "select" in step:
        step["input"] = step.pop("select")

    return step


def fix_scenario(scenario: dict) -> dict:
    for key in ("preconditions", "steps"):
        if key in scenario and isinstance(scenario[key], list):
            new_list = []
            for st in scenario[key]:
                fixed = fix_step(st)
                if fixed is not None:
                    new_list.append(fixed)
            scenario[key] = new_list
    return scenario


def fix_file(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    stats = {"html_dropped": 0, "navcomp_removed": 0, "attr_renamed": 0, "select_renamed": 0}

    for scenario in data.get("scenarios", []):
        for key in ("preconditions", "steps"):
            steps = scenario.get(key, [])
            new_steps = []
            for st in steps:
                # count before mutation
                if st.get("type") == "capture" and st.get("capture", {}).get("kind") == "html":
                    stats["html_dropped"] += 1
                    continue
                if st.get("type") == "capture":
                    cap = st.get("capture", {})
                    if cap.get("kind") == "attribute" and "attribute" in cap:
                        cap["attributeName"] = cap.pop("attribute")
                        st["capture"] = cap
                        stats["attr_renamed"] += 1
                if "expectedSignals" in st and isinstance(st["expectedSignals"], list):
                    before = len(st["expectedSignals"])
                    st["expectedSignals"] = [s for s in st["expectedSignals"] if s.get("type") != "navigationComplete"]
                    stats["navcomp_removed"] += before - len(st["expectedSignals"])
                    if not st["expectedSignals"]:
                        del st["expectedSignals"]
                if st.get("type") == "select" and "select" in st:
                    st["input"] = st.pop("select")
                    stats["select_renamed"] += 1
                new_steps.append(st)
            scenario[key] = new_steps

    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return stats


def main():
    grand_total = {"html_dropped": 0, "navcomp_removed": 0, "attr_renamed": 0, "select_renamed": 0}
    for site in SITES:
        path = SCRATCH / f"reference-qa-{site}.json"
        stats = fix_file(path)
        for k, v in stats.items():
            grand_total[k] += v
        print(f"{site:12s} html_dropped={stats['html_dropped']:2d} navcomp={stats['navcomp_removed']:2d} attr_rename={stats['attr_renamed']:2d} select_rename={stats['select_renamed']:2d}")
    print("---")
    print(f"GRAND_TOTAL  html_dropped={grand_total['html_dropped']} navcomp={grand_total['navcomp_removed']} attr_rename={grand_total['attr_renamed']} select_rename={grand_total['select_renamed']}")


if __name__ == "__main__":
    main()
