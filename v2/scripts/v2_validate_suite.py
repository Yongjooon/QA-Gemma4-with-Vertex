"""v2 학습 데이터 + 추론 결과 검증기.

3 역할:
  1. 학습 데이터 필터 — teacher 가 생성한 suite 중 통과만 학습에 채택
  2. eval 지표 — held-out brief 추론 결과 자동 채점
  3. 추론 안전망 — 운영 추론마다 결과 재검증

contract: docs/v2학습계획.md §3.7 + scratch/contract_compact.md 참조.
"""
from __future__ import annotations

import json
import math
import re
import sys
from collections import Counter
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Iterable

# ─── 화이트리스트 (QA Execution Contract) ─────────────────────────────────
STEP_TYPES = frozenset({
    "goto", "click", "fill", "press", "select", "check", "uncheck",
    "waitFor", "scrollToElement", "scroll", "expect", "capture",
})
MATCHERS = frozenset({
    "toBeVisible", "toBeHidden", "toHaveText", "toContainText",
    "toHaveURL", "toContainURL", "toHaveValue", "toHaveAttribute",
    "toHaveCountGreaterThan", "toSatisfyAny", "textOrAriaStateChanged",
    "toChangeFromStored", "toHaveScrollYLessThanOrEqual",
})
CAPTURE_KINDS = frozenset({
    "text", "innerText", "textContent", "value", "attribute",
    "aria", "screenshot", "visible", "url", "scrollY",
})
SIGNAL_TYPES = frozenset({
    "urlChanged", "urlChangedOptional", "domChanged", "domChangedOptional",
    "scrollChanged", "networkRequest", "elementVisible",
})
PRIORITIES = frozenset({"P0", "P1", "P2"})

# 매처별 필수 필드
MATCHERS_NEED_VALUE = frozenset({
    "toHaveURL", "toContainURL", "toHaveText", "toContainText",
    "toHaveValue", "toHaveAttribute", "toHaveCountGreaterThan",
    "toHaveScrollYLessThanOrEqual",
    "toSatisfyAny",   # value 는 list 형 — 아래 _LIST 에서 추가 검증
})
MATCHERS_NEED_STORED_KEY = frozenset({"toChangeFromStored"})
MATCHERS_NEED_ATTRIBUTE = frozenset({"toHaveAttribute"})
MATCHERS_NEED_LIST = frozenset({"toSatisfyAny"})

# step 타입별 필수 필드 검사 규칙
STEP_RULES: dict[str, dict[str, Any]] = {
    "goto":            {"requires": ["url"],          "forbids": ["targetRef"]},
    "click":           {"requires": ["targetRef"]},
    "fill":            {"requires": ["targetRef", "input"]},
    "press":           {"requires": ["targetRef"]},
    "select":          {"requires": ["targetRef", "input"]},
    "check":           {"requires": ["targetRef"]},
    "uncheck":         {"requires": ["targetRef"]},
    "waitFor":         {"requires": ["targetRef", "waitFor"]},
    "scrollToElement": {"requires": ["targetRef"]},
    "scroll":          {"requires": []},
    "expect":          {"requires": ["assertion"]},
    "capture":         {"requires": ["capture"]},
}


# ─── 결과 자료구조 ──────────────────────────────────────────────────────
@dataclass
class ValidationError:
    code: str           # 머신 판독용 코드 (예: "matcher_invalid")
    path: str           # JSON 경로 (예: "scenarios[0].steps[2].assertion.matcher")
    message: str        # 사람용 설명
    severity: str = "error"   # "error" | "warning"


@dataclass
class ValidationStats:
    step_type_counts: Counter = field(default_factory=Counter)
    matcher_counts: Counter = field(default_factory=Counter)
    signal_counts: Counter = field(default_factory=Counter)
    capture_kind_counts: Counter = field(default_factory=Counter)
    cluster_counts: Counter = field(default_factory=Counter)        # category(cluster) 분포
    priority_counts: Counter = field(default_factory=Counter)        # P0/P1/P2 분포
    scenario_count: int = 0
    avg_steps_per_scenario: float = 0.0
    avg_step_type_diversity_per_scenario: float = 0.0  # 시나리오 1개 안의 unique step type 평균
    nodeid_references: int = 0
    nodeid_hallucinations: int = 0
    qualified_nodeid_count: int = 0       # qualifiedNodeId 형식 (page:node) 개수
    raw_nodeid_count: int = 0             # 단순 node-XXX 만 (page prefix 없음)
    cross_page_scenarios: int = 0         # 1개 시나리오 안에서 여러 페이지 nodeId 사용
    cross_page_with_signal: int = 0       # 그 중 페이지 전환에 urlChanged signal 있는 것
    data_template_references: set[str] = field(default_factory=set)
    data_template_undefined: set[str] = field(default_factory=set)
    has_reasoning: bool = False
    reasoning_length: int = 0


@dataclass
class ValidationResult:
    ok: bool
    errors: list[ValidationError]
    warnings: list[ValidationError]
    stats: ValidationStats

    def to_dict(self) -> dict:
        return {
            "ok": self.ok,
            "errors": [asdict(e) for e in self.errors],
            "warnings": [asdict(w) for w in self.warnings],
            "stats": {
                "step_type_counts": dict(self.stats.step_type_counts),
                "matcher_counts": dict(self.stats.matcher_counts),
                "signal_counts": dict(self.stats.signal_counts),
                "capture_kind_counts": dict(self.stats.capture_kind_counts),
                "cluster_counts": dict(self.stats.cluster_counts),
                "priority_counts": dict(self.stats.priority_counts),
                "scenario_count": self.stats.scenario_count,
                "avg_steps_per_scenario": self.stats.avg_steps_per_scenario,
                "avg_step_type_diversity_per_scenario": self.stats.avg_step_type_diversity_per_scenario,
                "nodeid_references": self.stats.nodeid_references,
                "nodeid_hallucinations": self.stats.nodeid_hallucinations,
                "qualified_nodeid_count": self.stats.qualified_nodeid_count,
                "raw_nodeid_count": self.stats.raw_nodeid_count,
                "cross_page_scenarios": self.stats.cross_page_scenarios,
                "cross_page_with_signal": self.stats.cross_page_with_signal,
                "data_template_references": sorted(self.stats.data_template_references),
                "data_template_undefined": sorted(self.stats.data_template_undefined),
                "has_reasoning": self.stats.has_reasoning,
                "reasoning_length": self.stats.reasoning_length,
            },
        }


# ─── brief / analysis-summary lookup ─────────────────────────────────
def _qualify(nid: str, page_safe_name: str | None) -> str:
    """raw nodeId → qualifiedNodeId 변환 (pageArtifactSafeName:nodeId)."""
    if not page_safe_name:
        return nid
    if ":" in nid:                # 이미 qualifiedNodeId
        return nid
    return f"{page_safe_name}:{nid}"


def collect_valid_node_ids(brief_or_analysis: dict | None) -> set[str]:
    """단일 brief 또는 analysis-summary 에서 모든 nodeId 수집.

    - page brief 모드: actionCandidates / assertionTargets / elements 의 nodeId 그대로
    - analysis-summary 모드: pageBriefs[].actionCandidates 의 qualifiedNodeId
      (없으면 pageArtifactSafeName + ":" + nodeId 로 합성)
    """
    if not isinstance(brief_or_analysis, dict):
        return set()
    out: set[str] = set()

    # analysis-summary 모드 — pageBriefs 또는 pageSummaries 키
    page_collections = []
    for k in ("pageBriefs", "pageSummaries"):
        if isinstance(brief_or_analysis.get(k), list):
            page_collections.append(brief_or_analysis[k])

    if page_collections:
        for pages in page_collections:
            for page in pages:
                if not isinstance(page, dict):
                    continue
                psn = page.get("artifactSafeName") or page.get("pageArtifactSafeName")
                for key in ("actionCandidates", "assertionTargets", "elements"):
                    for item in (page.get(key) or []):
                        if not isinstance(item, dict):
                            continue
                        nid = item.get("qualifiedNodeId") or item.get("nodeId")
                        if isinstance(nid, str) and nid:
                            out.add(_qualify(nid, psn))
        return out

    # page brief 모드 (v2 1차 호환 유지)
    for key in ("actionCandidates", "assertionTargets", "elements"):
        for item in (brief_or_analysis.get(key) or []):
            if isinstance(item, dict):
                nid = item.get("nodeId")
                if isinstance(nid, str) and nid:
                    out.add(nid)
    return out


def detect_input_mode(brief_or_analysis: dict | None) -> str:
    """입력이 'page-brief' 또는 'analysis-summary' 인지 판별."""
    if not isinstance(brief_or_analysis, dict):
        return "unknown"
    if "pageBriefs" in brief_or_analysis or "pageSummaries" in brief_or_analysis:
        return "analysis-summary"
    if "actionCandidates" in brief_or_analysis or "page" in brief_or_analysis:
        return "page-brief"
    return "unknown"


# ─── 시나리오 분포 (cluster) 가이드 ─────────────────────────────────
SCENARIO_CLUSTERS = frozenset({
    "smoke", "regression", "e2e", "deferredDynamic",
    "authSensitive", "externalNavigation", "contentDiscovery",
})

CLUSTER_RATIO_GUIDE = {
    "smoke":              (0.05, 0.25),
    "regression":         (0.15, 0.50),
    "e2e":                (0.03, 0.25),
    "deferredDynamic":    (0.05, 0.25),
    "authSensitive":      (0.02, 0.20),
    "externalNavigation": (0.02, 0.20),
    "contentDiscovery":   (0.03, 0.25),
}


# ─── 메인 검증 ──────────────────────────────────────────────────────
TEMPLATE_RE = re.compile(r"\$\{(?:data\.)?(\w+)\}")
TEMPLATE_RESERVED = frozenset({"captured", "credential", "runtime", "env"})


def _extract_target_node_id(target_ref: Any) -> str | None:
    if not isinstance(target_ref, dict):
        return None
    nid = target_ref.get("nodeId")
    return nid if isinstance(nid, str) else None


def _validate_step(
    step: Any,
    *,
    path: str,
    valid_node_ids: set[str],
    scenario_data_keys: set[str],
    errors: list[ValidationError],
    warnings: list[ValidationError],
    stats: ValidationStats,
) -> None:
    if not isinstance(step, dict):
        errors.append(ValidationError("step_not_object", path, "step must be an object"))
        return

    if "step" in step and "type" not in step:
        errors.append(ValidationError("step_legacy_field", path,
                                      "uses legacy 'step' field, contract requires 'type'"))
    t = step.get("type")
    if not isinstance(t, str):
        errors.append(ValidationError("step_type_missing", path, "step.type missing or not a string"))
        return
    if t not in STEP_TYPES:
        errors.append(ValidationError("step_type_invalid", f"{path}.type",
                                      f"'{t}' not in whitelist (12 step types)"))
        return

    stats.step_type_counts[t] += 1

    rules = STEP_RULES.get(t, {})
    for req in rules.get("requires", []):
        if req not in step:
            errors.append(ValidationError("step_field_missing", f"{path}.{req}",
                                          f"step type '{t}' requires field '{req}'"))
    for forb in rules.get("forbids", []):
        if forb in step:
            errors.append(ValidationError("step_field_forbidden", f"{path}.{forb}",
                                          f"step type '{t}' must not have field '{forb}'"))

    # targetRef.nodeId 환각 검증
    target = step.get("targetRef")
    nid = _extract_target_node_id(target)
    if nid is not None:
        stats.nodeid_references += 1
        if valid_node_ids and nid not in valid_node_ids:
            stats.nodeid_hallucinations += 1
            errors.append(ValidationError("nodeid_hallucinated", f"{path}.targetRef.nodeId",
                                          f"nodeId '{nid}' not in brief"))

    # type 별 추가 검증
    if t == "goto":
        if not isinstance(step.get("url"), str) or not step["url"]:
            errors.append(ValidationError("goto_url_missing", f"{path}.url",
                                          "goto step requires non-empty url"))

    if t == "fill":
        inp = step.get("input")
        if isinstance(inp, dict):
            if "valueTemplate" not in inp and "value" not in inp:
                errors.append(ValidationError("fill_input_missing_value",
                                              f"{path}.input",
                                              "fill.input must have valueTemplate or value"))
            for key in ("valueTemplate", "value"):
                v = inp.get(key)
                if isinstance(v, str):
                    for m in TEMPLATE_RE.finditer(v):
                        ref = m.group(1)
                        if ref in TEMPLATE_RESERVED:
                            continue
                        stats.data_template_references.add(ref)
                        if ref not in scenario_data_keys:
                            stats.data_template_undefined.add(ref)
                            errors.append(ValidationError(
                                "data_template_undefined",
                                f"{path}.input.{key}",
                                f"template ${{data.{ref}}} not defined in scenario.data",
                            ))
        else:
            errors.append(ValidationError("fill_input_not_object",
                                          f"{path}.input",
                                          "fill.input must be an object"))
        if "value" in step and "input" in step:
            errors.append(ValidationError("fill_flat_value", f"{path}.value",
                                          "flat 'value' on fill step (must be inside input)"))

    if t == "select":
        inp = step.get("input")
        if not isinstance(inp, dict) or "value" not in inp:
            errors.append(ValidationError("select_input_value_missing",
                                          f"{path}.input.value",
                                          "select.input.value missing"))

    if t == "waitFor":
        wf = step.get("waitFor")
        if not isinstance(wf, dict) or not wf.get("kind"):
            errors.append(ValidationError("waitfor_kind_missing", f"{path}.waitFor.kind",
                                          "waitFor.kind missing"))

    if t == "capture":
        cap = step.get("capture")
        if not isinstance(cap, dict):
            errors.append(ValidationError("capture_object_missing", f"{path}.capture",
                                          "capture step requires capture object"))
        else:
            kind = cap.get("kind")
            if kind not in CAPTURE_KINDS:
                errors.append(ValidationError("capture_kind_invalid", f"{path}.capture.kind",
                                              f"'{kind}' not in 10 capture kinds"))
            else:
                stats.capture_kind_counts[kind] += 1
            if not cap.get("saveAs"):
                errors.append(ValidationError("capture_saveas_missing", f"{path}.capture.saveAs",
                                              "capture.saveAs missing (where to store)"))

    if t == "expect":
        a = step.get("assertion")
        if not isinstance(a, dict):
            errors.append(ValidationError("expect_assertion_missing", f"{path}.assertion",
                                          "expect step requires assertion object"))
        else:
            m = a.get("matcher")
            if m not in MATCHERS:
                errors.append(ValidationError("matcher_invalid", f"{path}.assertion.matcher",
                                              f"'{m}' not in 13 matcher whitelist"))
            else:
                stats.matcher_counts[m] += 1
                if m in MATCHERS_NEED_VALUE and "value" not in a:
                    errors.append(ValidationError("matcher_value_missing",
                                                  f"{path}.assertion.value",
                                                  f"matcher '{m}' requires value"))
                if m in MATCHERS_NEED_STORED_KEY and "storedKey" not in a:
                    errors.append(ValidationError("matcher_storedkey_missing",
                                                  f"{path}.assertion.storedKey",
                                                  f"matcher '{m}' requires storedKey"))
                if m in MATCHERS_NEED_ATTRIBUTE and "attributeName" not in a and "attribute" not in a:
                    errors.append(ValidationError("matcher_attribute_missing",
                                                  f"{path}.assertion.attributeName",
                                                  f"matcher '{m}' requires attributeName"))
                if m in MATCHERS_NEED_LIST:
                    # toSatisfyAny.value 는 [{type, value}, ...] 배열
                    val = a.get("value")
                    if not isinstance(val, list) or not val:
                        errors.append(ValidationError("matcher_list_missing",
                                                      f"{path}.assertion.value",
                                                      "toSatisfyAny.value must be non-empty list"))

            # assertion 의 평탄 matcher 의 targetRef.nodeId 환각도 검증
            a_target = a.get("targetRef")
            a_nid = _extract_target_node_id(a_target)
            if a_nid is not None:
                stats.nodeid_references += 1
                if valid_node_ids and a_nid not in valid_node_ids:
                    stats.nodeid_hallucinations += 1
                    errors.append(ValidationError(
                        "nodeid_hallucinated", f"{path}.assertion.targetRef.nodeId",
                        f"nodeId '{a_nid}' not in brief",
                    ))

        if "matcher" in step and isinstance(step.get("assertion"), dict):
            errors.append(ValidationError("matcher_flat_on_expect", f"{path}.matcher",
                                          "matcher must be inside assertion object, not flat"))

    # expectedSignals 검증
    if "expectedSignal" in step and "expectedSignals" not in step:
        errors.append(ValidationError("expected_signal_singular", f"{path}.expectedSignal",
                                      "expectedSignal singular field — must be expectedSignals (array of objects)"))
    sigs = step.get("expectedSignals")
    if sigs is not None:
        if not isinstance(sigs, list):
            errors.append(ValidationError("expected_signals_not_list", f"{path}.expectedSignals",
                                          "expectedSignals must be an array"))
        else:
            for i, sig in enumerate(sigs):
                spath = f"{path}.expectedSignals[{i}]"
                if not isinstance(sig, dict):
                    errors.append(ValidationError("signal_not_object", spath,
                                                  "expectedSignals item must be {type, required}"))
                    continue
                stype = sig.get("type")
                if stype not in SIGNAL_TYPES:
                    errors.append(ValidationError("signal_type_invalid", f"{spath}.type",
                                                  f"'{stype}' not in 7 signal types"))
                else:
                    stats.signal_counts[stype] += 1
                if "required" in sig and not isinstance(sig["required"], bool):
                    warnings.append(ValidationError("signal_required_not_bool",
                                                    f"{spath}.required",
                                                    "required should be bool",
                                                    severity="warning"))

    # priority 검증 (step 자체에는 없지만 일부 모델이 잘못 넣음)
    if "priority" in step and step["priority"] not in PRIORITIES:
        warnings.append(ValidationError("step_has_priority", f"{path}.priority",
                                        "priority belongs on scenario, not step",
                                        severity="warning"))


def validate_suite(suite: Any, brief: dict | None = None,
                   *, strict: bool = True) -> ValidationResult:
    """단일 QA suite JSON 을 검증.

    Args:
      suite: 모델 출력 또는 teacher 출력 (dict 또는 raw 문자열)
      brief: scenarioBrief — nodeId 환각 검증용 (None 이면 환각 검증 skip)
      strict: True 면 warning 도 ok=False 로 (학습 데이터 필터용)
    """
    errors: list[ValidationError] = []
    warnings: list[ValidationError] = []
    stats = ValidationStats()

    if isinstance(suite, str):
        try:
            suite = json.loads(suite)
        except json.JSONDecodeError as e:
            return ValidationResult(
                ok=False,
                errors=[ValidationError("json_parse_error", "$",
                                        f"line {e.lineno} col {e.colno}: {e.msg}")],
                warnings=[], stats=stats,
            )

    if not isinstance(suite, dict):
        return ValidationResult(
            ok=False,
            errors=[ValidationError("suite_not_object", "$", "suite must be a JSON object")],
            warnings=[], stats=stats,
        )

    valid_node_ids = collect_valid_node_ids(brief) if brief else set()
    input_mode = detect_input_mode(brief)

    # reasoning 필드 (CoT distillation) — analysis-summary 모드에서 권장
    reasoning = suite.get("reasoning")
    if isinstance(reasoning, str):
        stats.has_reasoning = True
        stats.reasoning_length = len(reasoning)
        if input_mode == "analysis-summary" and len(reasoning) < 200:
            warnings.append(ValidationError("reasoning_too_short", "$.reasoning",
                                            "reasoning < 200 chars (권장 200~1000)",
                                            severity="warning"))
    elif input_mode == "analysis-summary":
        warnings.append(ValidationError("reasoning_missing", "$.reasoning",
                                        "service-level suite 에는 reasoning 필드 권장",
                                        severity="warning"))

    # 최상위 필수 필드
    for req in ("suiteId", "scenarios"):
        if req not in suite:
            errors.append(ValidationError("suite_field_missing", f"$.{req}",
                                          f"top-level field '{req}' missing"))

    # defaults / environment / analysisContext 권장
    for key in ("defaults", "environment", "analysisContext"):
        if key not in suite:
            warnings.append(ValidationError("suite_field_recommended", f"$.{key}",
                                            f"top-level field '{key}' missing (recommended)",
                                            severity="warning"))

    if isinstance(suite.get("defaults"), dict):
        defaults = suite["defaults"]
        for k in ("executionPolicy", "safety"):
            if k not in defaults:
                warnings.append(ValidationError("defaults_field_recommended", f"$.defaults.{k}",
                                                f"defaults.{k} missing",
                                                severity="warning"))

    scenarios = suite.get("scenarios")
    if not isinstance(scenarios, list) or not scenarios:
        errors.append(ValidationError("scenarios_empty", "$.scenarios",
                                      "scenarios must be a non-empty array"))
    else:
        stats.scenario_count = len(scenarios)
        total_steps = 0
        scenario_ids: list[str] = []
        for sc_idx, sc in enumerate(scenarios):
            sc_path = f"$.scenarios[{sc_idx}]"
            if not isinstance(sc, dict):
                errors.append(ValidationError("scenario_not_object", sc_path,
                                              "scenario must be an object"))
                continue
            sid = sc.get("scenarioId")
            if not isinstance(sid, str) or not sid:
                errors.append(ValidationError("scenario_id_missing", f"{sc_path}.scenarioId",
                                              "scenarioId required"))
            else:
                if sid in scenario_ids:
                    errors.append(ValidationError("scenario_id_duplicate",
                                                  f"{sc_path}.scenarioId",
                                                  f"duplicate scenarioId '{sid}'"))
                scenario_ids.append(sid)

            pri = sc.get("priority")
            if pri is not None and pri not in PRIORITIES:
                warnings.append(ValidationError("priority_invalid", f"{sc_path}.priority",
                                                f"priority '{pri}' not in P0/P1/P2",
                                                severity="warning"))
            elif pri in PRIORITIES:
                stats.priority_counts[pri] += 1

            # category(cluster) 분포 추적
            category = sc.get("category")
            if isinstance(category, str):
                if category in SCENARIO_CLUSTERS:
                    stats.cluster_counts[category] += 1
                else:
                    warnings.append(ValidationError("category_invalid", f"{sc_path}.category",
                                                    f"category '{category}' not in 7 cluster",
                                                    severity="warning"))

            data_keys: set[str] = set()
            sc_data = sc.get("data")
            if isinstance(sc_data, dict):
                data_keys = set(sc_data.keys())
            elif sc_data is None:
                pass
            else:
                errors.append(ValidationError("scenario_data_not_object",
                                              f"{sc_path}.data",
                                              "scenario.data must be an object"))

            scenario_pages: set[str] = set()              # 이 시나리오에서 등장한 페이지 prefix
            scenario_step_types: set[str] = set()         # 이 시나리오의 unique step type
            scenario_has_url_signal = False
            for kind in ("preconditions", "steps"):
                arr = sc.get(kind) or []
                if kind == "steps" and not arr:
                    errors.append(ValidationError("steps_empty", f"{sc_path}.steps",
                                                  "scenario.steps must not be empty"))
                if not isinstance(arr, list):
                    errors.append(ValidationError(f"{kind}_not_array", f"{sc_path}.{kind}",
                                                  f"{kind} must be an array"))
                    continue
                for st_idx, step in enumerate(arr):
                    _validate_step(
                        step,
                        path=f"{sc_path}.{kind}[{st_idx}]",
                        valid_node_ids=valid_node_ids,
                        scenario_data_keys=data_keys,
                        errors=errors, warnings=warnings, stats=stats,
                    )
                    # 페이지 prefix 추출 + qualifiedNodeId 통계
                    if isinstance(step, dict):
                        if step.get("type"):
                            scenario_step_types.add(step["type"])
                        for ref_path in (step.get("targetRef"), (step.get("assertion") or {}).get("targetRef")):
                            if isinstance(ref_path, dict):
                                nid = ref_path.get("nodeId")
                                if isinstance(nid, str) and nid:
                                    if ":" in nid:
                                        stats.qualified_nodeid_count += 1
                                        scenario_pages.add(nid.split(":", 1)[0])
                                    else:
                                        stats.raw_nodeid_count += 1
                                        # analysis-summary 모드에서는 qualifiedNodeId 사용해야
                                        if input_mode == "analysis-summary":
                                            errors.append(ValidationError(
                                                "raw_nodeid_in_service_mode",
                                                f"{sc_path}.{kind}[{st_idx}]...nodeId",
                                                f"service mode 에선 qualifiedNodeId 형식 (page:node-XXX) 필수, '{nid}' 발견",
                                            ))
                        # urlChanged signal 감지
                        for s in (step.get("expectedSignals") or []):
                            if isinstance(s, dict) and s.get("type") in ("urlChanged", "urlChangedOptional"):
                                scenario_has_url_signal = True
                    if kind == "steps":
                        total_steps += 1

            # 시나리오 단위: cross-page + step diversity 집계
            if len(scenario_pages) >= 2:
                stats.cross_page_scenarios += 1
                if scenario_has_url_signal:
                    stats.cross_page_with_signal += 1
                else:
                    warnings.append(ValidationError(
                        "cross_page_without_url_signal",
                        f"{sc_path}",
                        "여러 페이지의 nodeId 사용하지만 urlChanged signal 없음 — 페이지 전환 표시 권장",
                        severity="warning",
                    ))
            if scenario_step_types:
                stats.avg_step_type_diversity_per_scenario += len(scenario_step_types)

        if scenarios:
            stats.avg_steps_per_scenario = total_steps / len(scenarios)
            stats.avg_step_type_diversity_per_scenario /= len(scenarios)

    ok = not errors
    if strict and warnings:
        # strict 모드에서도 warning 만으로는 reject 하지 않음 — code 가 명시적으로 strict 분기
        pass

    return ValidationResult(ok=ok, errors=errors, warnings=warnings, stats=stats)


# ─── 데이터셋 단위 집계 (entropy 등 stratify 지표) ──────────────────
def aggregate_stats(results: Iterable[ValidationResult]) -> dict[str, Any]:
    """여러 suite 의 ValidationResult 를 모아 데이터셋 다양성 지표 산출."""
    agg_step = Counter()
    agg_matcher = Counter()
    agg_signal = Counter()
    agg_capture = Counter()
    agg_cluster = Counter()
    agg_priority = Counter()
    pass_count = 0
    total = 0
    halluc = 0
    halluc_refs = 0
    template_undef = 0
    scenario_total = 0
    step_total = 0
    cross_page_total = 0
    cross_page_with_signal_total = 0
    qualified_total = 0
    raw_total = 0
    reasoning_count = 0
    for r in results:
        total += 1
        if r.ok:
            pass_count += 1
        agg_step.update(r.stats.step_type_counts)
        agg_matcher.update(r.stats.matcher_counts)
        agg_signal.update(r.stats.signal_counts)
        agg_capture.update(r.stats.capture_kind_counts)
        agg_cluster.update(r.stats.cluster_counts)
        agg_priority.update(r.stats.priority_counts)
        halluc += r.stats.nodeid_hallucinations
        halluc_refs += r.stats.nodeid_references
        template_undef += len(r.stats.data_template_undefined)
        scenario_total += r.stats.scenario_count
        step_total += int(r.stats.avg_steps_per_scenario * r.stats.scenario_count)
        cross_page_total += r.stats.cross_page_scenarios
        cross_page_with_signal_total += r.stats.cross_page_with_signal
        qualified_total += r.stats.qualified_nodeid_count
        raw_total += r.stats.raw_nodeid_count
        if r.stats.has_reasoning:
            reasoning_count += 1

    def entropy(counter: Counter) -> float:
        n = sum(counter.values())
        if not n:
            return 0.0
        return -sum((c / n) * math.log2(c / n) for c in counter.values() if c)

    def coverage(counter: Counter, whitelist: frozenset[str]) -> float:
        return len([k for k in whitelist if counter.get(k, 0) > 0]) / len(whitelist)

    return {
        "total_suites": total,
        "pass_count": pass_count,
        "pass_rate": pass_count / total if total else 0.0,
        "scenario_total": scenario_total,
        "step_total": step_total,
        "step_type": {
            "counts": dict(agg_step),
            "entropy": entropy(agg_step),
            "coverage": coverage(agg_step, STEP_TYPES),
        },
        "matcher": {
            "counts": dict(agg_matcher),
            "entropy": entropy(agg_matcher),
            "coverage": coverage(agg_matcher, MATCHERS),
        },
        "signal": {
            "counts": dict(agg_signal),
            "entropy": entropy(agg_signal),
            "coverage": coverage(agg_signal, SIGNAL_TYPES),
        },
        "capture_kind": {
            "counts": dict(agg_capture),
            "entropy": entropy(agg_capture),
            "coverage": coverage(agg_capture, CAPTURE_KINDS),
        },
        "cluster": {
            "counts": dict(agg_cluster),
            "entropy": entropy(agg_cluster),
            "coverage": coverage(agg_cluster, SCENARIO_CLUSTERS),
        },
        "priority_counts": dict(agg_priority),
        "cross_page_scenarios": cross_page_total,
        "cross_page_with_signal": cross_page_with_signal_total,
        "cross_page_ratio": (cross_page_total / scenario_total) if scenario_total else 0.0,
        "qualified_nodeid_total": qualified_total,
        "raw_nodeid_total": raw_total,
        "qualified_ratio": (qualified_total / max(qualified_total + raw_total, 1)),
        "reasoning_present_ratio": (reasoning_count / total) if total else 0.0,
        "nodeid_hallucination_rate": halluc / halluc_refs if halluc_refs else 0.0,
        "data_template_undef_total": template_undef,
    }


# ─── CLI ─────────────────────────────────────────────────────────
def _cli_validate(suite_path: Path, brief_path: Path | None) -> int:
    suite = json.loads(suite_path.read_text(encoding="utf-8"))
    brief = json.loads(brief_path.read_text(encoding="utf-8")) if brief_path else None
    result = validate_suite(suite, brief=brief)
    print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
    return 0 if result.ok else 1


def _cli_aggregate(jsonl_path: Path) -> int:
    """jsonl: each line {suite, brief?}"""
    results = []
    with jsonl_path.open(encoding="utf-8") as f:
        for line in f:
            row = json.loads(line)
            results.append(validate_suite(row.get("suite"), brief=row.get("brief")))
    print(json.dumps(aggregate_stats(results), ensure_ascii=False, indent=2))
    return 0


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        print("\nusage:")
        print("  python v2_validate_suite.py <suite.json> [brief.json]")
        print("  python v2_validate_suite.py --aggregate <pairs.jsonl>")
        return 2
    if sys.argv[1] == "--aggregate":
        return _cli_aggregate(Path(sys.argv[2]))
    suite_p = Path(sys.argv[1])
    brief_p = Path(sys.argv[2]) if len(sys.argv) > 2 else None
    return _cli_validate(suite_p, brief_p)


if __name__ == "__main__":
    sys.exit(main())
