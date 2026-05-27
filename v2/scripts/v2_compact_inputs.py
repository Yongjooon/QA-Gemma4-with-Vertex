#!/usr/bin/env python3
"""학습 빌더와 추론 게이트웨이가 공유하는 입력 압축 + mojibake 정제 모듈.

핵심 함수:
  - MojibakeStats : 정제 통계 누적 클래스
  - fix_mojibake(s, stats=None) : latin-1→utf-8 휴리스틱
  - compact_site_summary(ss, stats=None) : site-summary slim
  - compact_analysis_summary(an, referenced_pages=None, stats=None) : analysis-summary slim
  - collect_referenced_pages(suite) : suite scenarios 가 참조한 페이지 set
  - DEFAULT_AUGMENTATION : 추론 시 사용자가 안 주면 쓸 정책 default

학습 빌더(v2_build_sft_jsonl_qwen3.py) 와 추론 게이트웨이가 이 모듈을 import 해 동일한
입력 형태를 보장한다. (분포 일관성 확보)
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field

# ─── Mojibake 통계 ────────────────────────────────

MOJIBAKE_CHARS = "æíëçãõüÃÂîôûñ"


@dataclass
class MojibakeStats:
    detected: int = 0           # mojibake 시그니처 발견된 string 수
    recovered: int = 0          # latin-1→utf-8 복원 성공
    failed: int = 0             # 복원 실패 (비ASCII 보존하되 학습 시 drop 권장)
    failed_samples: list[str] = field(default_factory=list)

    def merge(self, other: "MojibakeStats") -> None:
        self.detected += other.detected
        self.recovered += other.recovered
        self.failed += other.failed
        # sample 은 최대 10개만
        for s in other.failed_samples:
            if len(self.failed_samples) < 10:
                self.failed_samples.append(s)

    def to_dict(self) -> dict:
        return {
            "detected": self.detected,
            "recovered": self.recovered,
            "failed": self.failed,
            "recovery_rate": (self.recovered / self.detected) if self.detected else 1.0,
            "failed_samples": self.failed_samples[:10],
        }


def _has_hangul(s: str) -> bool:
    """한글 unicode block (가-힣 + 자음모음) 등장 검증."""
    return any(
        "가" <= c <= "힯" or "ㄱ" <= c <= "㆏"
        for c in s
    )


def fix_mojibake(s: str, stats: MojibakeStats | None = None) -> str:
    """깨진 한글(latin-1로 잘못 decode된 utf-8) 복원 시도.

    핵심: 시그니처 문자만으로는 false positive 가 큼 (정상 다국어 'SãoPaulo' 등).
    → latin-1 round-trip 후 결과에 한글 block 이 등장하는 경우에만 mojibake 로 판정.

    복원 실패 시:
      - stats 가 주어지면 failed 카운트 + 샘플 기록
      - 원본 그대로 반환 (호출자가 학습에서 drop 결정 가능)
    """
    if not s:
        return s
    # 1차: 시그니처 문자 없으면 정상 — 빠른 return
    if not any(c in s for c in MOJIBAKE_CHARS):
        return s
    # 2차: 복원 시도
    try:
        recovered = s.encode("latin-1").decode("utf-8")
    except Exception:
        # latin-1 round-trip 자체가 실패 → 원본이 정상 다국어 (예: 'SãoPaulo')
        # mojibake 아님. silent return.
        return s
    # 3차: 복원 결과에 한글이 나타나야 진짜 한국어 mojibake 로 인정
    if not _has_hangul(recovered):
        return s   # false positive (정상 다국어 텍스트)
    if stats is not None:
        stats.detected += 1
        stats.recovered += 1
    return recovered


# ─── site-summary 압축 ────────────────────────────

_SITE_PATTERN_KEEP_KEYS = {
    "patternId", "type", "subtype", "scenarioHints", "assertionHints",
    "recommendedTestTypes", "scenarioPriority", "executionComplexity",
    "requiresAuth", "requiresDeferredInteraction", "confidenceTier",
    "directGenerationAllowed", "recommendedScenarioCount",
    "observedCount", "observedPageCount", "commonAcrossPages",
}


def compact_site_summary(ss: dict, stats: MojibakeStats | None = None) -> dict:
    out = {
        "summaryVersion": ss.get("summaryVersion"),
        "site": ss.get("site"),
    }
    pgs = []
    for g in ss.get("pageGroups") or []:
        pgs.append({
            "group": g.get("group"),
            "count": g.get("count"),
            "examples": [fix_mojibake(x, stats) for x in (g.get("examples") or [])[:5]],
        })
    out["pageGroups"] = pgs

    fps = []
    for p in ss.get("functionalPatterns") or []:
        fp = {k: p[k] for k in _SITE_PATTERN_KEEP_KEYS if k in p}
        if p.get("examples"):
            fp["examples"] = [fix_mojibake(x, stats)[:60] for x in p["examples"][:5]]
        fps.append(fp)
    out["functionalPatterns"] = fps

    out["assertionVocabulary"] = ss.get("assertionVocabulary")
    out["scenarioClusters"] = ss.get("scenarioClusters")
    out["executionNotes"] = ss.get("executionNotes")
    return out


# ─── analysis-summary 압축 ────────────────────────

def compact_analysis_summary(
    an: dict,
    referenced_pages: set[str] | None = None,
    stats: MojibakeStats | None = None,
) -> dict:
    """augmented analysis_summary → 학습 input 압축본.

    referenced_pages 가 주어지면 해당 페이지만 풀 brief, 나머지는 stub.
    """
    pbs_compact = []
    for pb in an.get("pageBriefs") or []:
        name = pb.get("artifactSafeName")
        if referenced_pages is not None and name not in referenced_pages:
            pbs_compact.append({
                "artifactSafeName": name,
                "normalizedPath": pb.get("normalizedPath"),
                "title": fix_mojibake(pb.get("title") or "", stats)[:60],
                "elementCount": len(pb.get("elements") or []),
                "assertionTargetCount": len(pb.get("assertionTargets") or []),
            })
            continue
        elems = []
        for e in pb.get("elements") or []:
            text = fix_mojibake(e.get("text") or "", stats)[:60]
            keep = (
                e.get("autoScenarioEligible")
                or (e.get("candidateConfidence") or 0) >= 0.7
                or e.get("category") in ("login", "search", "form", "input", "button", "nav")
            )
            if keep:
                elems.append({
                    "nodeId": e.get("nodeId"),
                    "category": e.get("category"),
                    "importance": e.get("importance"),
                    "purpose": e.get("purpose"),
                    "text": text,
                })
        asserts = []
        for a in pb.get("assertionTargets") or []:
            if a.get("category") == "heading" and a.get("text"):
                asserts.append({
                    "nodeId": a.get("nodeId"),
                    "category": a.get("category"),
                    "text": fix_mojibake(a.get("text") or "", stats)[:60],
                    "tag": a.get("tag"),
                })
        pbs_compact.append({
            "artifactSafeName": name,
            "url": pb.get("url"),
            "normalizedPath": pb.get("normalizedPath"),
            "title": fix_mojibake(pb.get("title") or "", stats)[:60],
            "elements": elems,
            "assertionTargets": asserts[:10],
        })
    return {
        "schemaVersion": an.get("schemaVersion"),
        "site": an.get("site"),
        "pageBriefCount": len(pbs_compact),
        "pageBriefs": pbs_compact,
    }


# ─── suite scenarios 참조 페이지 ──────────────────

def collect_referenced_pages(suite: dict) -> set[str]:
    refs: set[str] = set()
    def walk(o):
        if isinstance(o, dict):
            if "nodeId" in o and isinstance(o["nodeId"], str):
                refs.add(o["nodeId"].split(":")[0])
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(suite.get("scenarios") or [])
    return refs


# ─── 추론 시 augmentation default ─────────────────

DEFAULT_AUGMENTATION = {
    "mix": "balanced",
    "priority_focus": "full_coverage",
    "suggested_persona": "senior_qa",
    "subset_size": "medium",
    "perturb": "none",
    "n_pages": None,
    "suggested_temperature": 0.7,
}


def normalize_augmentation(aug: dict | None) -> dict:
    """추론/학습 모두 동일 형태의 augmentation 메타 보장.
    누락 키는 default 로 채움."""
    out = dict(DEFAULT_AUGMENTATION)
    if aug:
        for k, v in aug.items():
            if v is not None:
                out[k] = v
    # user message 에 노출할 핵심 5필드만 keep
    return {
        "mix": out.get("mix"),
        "priority_focus": out.get("priority_focus"),
        "persona": out.get("suggested_persona") or out.get("persona"),
        "subset_size": out.get("subset_size"),
        "perturb": out.get("perturb"),
    }


def format_policy_section(aug: dict | None) -> str:
    """user message 의 [POLICY] 섹션 텍스트."""
    norm = normalize_augmentation(aug)
    return json.dumps(norm, ensure_ascii=False, separators=(",", ":"))
