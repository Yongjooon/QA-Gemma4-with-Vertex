#!/usr/bin/env python
"""사용자 첨부 NAVER scenarios.json 을 측정용으로 재구성.

원본 패턴 (60 scenarios):
- 모든 시나리오 NAVER-AUTH-XXX 형식
- 2-step variant: waitFor node-460 또는 node-465 한쪽만
- 4-step variant: 두 노드 모두 (s1+s2+s3 fallback+s4 fallback)
- 모든 tags = [@auth, @smoke, @auth_entry], priority=P0
- 동일 reasoning
"""

import json
from pathlib import Path

NODE_460 = "p001_anon_www_naver_com_:node-460"  # 로그인
NODE_465 = "p001_anon_www_naver_com_:node-465"  # 회원가입

COMMON_REASONING = (
    "NAVER 인증 (로그인/회원가입) 진입점은 서비스 이용 전 핵심 게이트이므로 "
    "waitFor + click 조합으로 노출 안정성과 라우팅을 함께 검증한다."
)

# 4-step variants (양쪽 노드 모두 다루는 시나리오)
FOUR_STEP_IDS = {7, 10, 15, 18, 21, 24, 27, 30, 33, 36, 39, 42, 45, 48, 51, 54, 57, 60}


def make_2step(nid: str) -> list[dict]:
    return [
        {
            "stepId": "s1", "type": "waitFor",
            "targetRef": {"nodeId": nid},
            "waitFor": {"kind": "visible"}, "timeoutMs": 4000,
            "resolution": {"preferred": "analysisNodeId", "strict": False},
            "name": "waitFor step",
        },
        {
            "stepId": "s2", "type": "waitFor",
            "targetRef": {"nodeId": nid},
            "waitFor": {"kind": "visible"}, "timeoutMs": 5000,
            "resolution": {"preferred": "analysisNodeId", "strict": False},
            "name": "waitFor step fallback",
        },
    ]


def make_4step() -> list[dict]:
    return [
        {"stepId": "s1", "type": "waitFor", "targetRef": {"nodeId": NODE_460},
         "waitFor": {"kind": "visible"}, "timeoutMs": 4000,
         "resolution": {"preferred": "analysisNodeId", "strict": False},
         "name": "waitFor step"},
        {"stepId": "s2", "type": "waitFor", "targetRef": {"nodeId": NODE_465},
         "waitFor": {"kind": "visible"}, "timeoutMs": 4000,
         "resolution": {"preferred": "analysisNodeId", "strict": False},
         "name": "waitFor step"},
        {"stepId": "s3", "type": "waitFor", "targetRef": {"nodeId": NODE_460},
         "waitFor": {"kind": "visible"}, "timeoutMs": 5000,
         "resolution": {"preferred": "analysisNodeId", "strict": False},
         "name": "waitFor step fallback"},
        {"stepId": "s4", "type": "waitFor", "targetRef": {"nodeId": NODE_465},
         "waitFor": {"kind": "visible"}, "timeoutMs": 5000,
         "resolution": {"preferred": "analysisNodeId", "strict": False},
         "name": "waitFor step fallback"},
    ]


def build_suite():
    scenarios = []
    for i in range(1, 61):
        sid = f"NAVER-AUTH-{i:03d}"
        # 짝수번호는 회원가입(node-465), 홀수번호는 로그인(node-460)
        is_signup = (i % 2 == 0)
        if i in FOUR_STEP_IDS:
            steps = make_4step()
        else:
            steps = make_2step(NODE_465 if is_signup else NODE_460)
        scenarios.append({
            "scenarioId": sid,
            "title": f"NAVER {'회원가입' if is_signup else '로그인'} 진입점 검증 (인증 진입 시나리오 {i})",
            "description": f"NAVER 홈 진입 후 {'회원가입' if is_signup else '로그인'} 링크 동작 검증",
            "authMode": "anonymous",
            "priority": "P0",
            "tags": ["@auth", "@smoke", "@auth_entry"],
            "data": {},
            "preconditions": [{
                "stepId": "pre-1", "type": "goto", "url": "/", "timeoutMs": 30000,
                "name": "goto step", "waitUntil": "domcontentloaded",
            }],
            "steps": steps,
            "reasoning": COMMON_REASONING,
        })

    return {
        "suiteId": "NAVER-2026-001",
        "title": "NAVER QA Suite Part 2 (auth + content + external + capture + query)",
        "description": "NAVER 인증 진입점 핵심 검증 (authSensitive smoke) + ...",
        "analysisContext": {
            "analysisJobId": "e7dcadf0-3e95-4054-a53b-7569ad7a1123",
            "finalUrl": "https://www.naver.com",
            "pageTitle": "NAVER",
        },
        "environment": {
            "baseURL": "https://www.naver.com", "locale": "ko-KR",
            "viewport": {"width": 1920, "height": 1080},
        },
        "defaults": {
            "executionPolicy": {
                "stopOnFailure": False, "maxStepRetries": 1, "timeoutMs": 15000,
                "expectTimeoutMs": 5000, "captureOnFailure": True, "captureOnSuccess": False,
            },
            "safety": {
                "allowExternalNavigation": False, "allowFileUpload": False,
                "allowDestructiveAction": False, "allowSensitiveAuthAction": False,
            },
        },
        "scenarios": scenarios,
    }


def main():
    out = Path(__file__).parent.parent / "data" / "baseline" / "scenarios_baseline.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    suite = build_suite()
    with open(out, "w", encoding="utf-8") as f:
        json.dump(suite, f, ensure_ascii=False, indent=2)
    print(f"baseline saved: {out} ({len(suite['scenarios'])} scenarios)")


if __name__ == "__main__":
    main()
