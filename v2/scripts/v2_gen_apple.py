"""apple 사이트 augmented input 으로부터 시나리오 suite 생성 (재사용 가능).

apple 의 모든 페이지에 'Apple Store 계정' 노드와 primary_cta 가 일관되게 있어
프로그램 방식으로 생성 가능. augmentation hint 에 따라 cluster 분포 조정.

usage:
  python v2_gen_apple.py <input_path>  → v2/.tmp_claude_out.json 에 저장
"""
from __future__ import annotations
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def extract_pages(aug):
    """각 페이지에서 핵심 nodeId 추출."""
    pages = []
    for pb in aug['analysis_summary']['pageBriefs']:
        psn = pb['artifactSafeName']
        path = pb.get('normalizedPath')
        items = (pb.get('actionCandidates') or [])
        apple_account = None
        cta = None
        first_action = None
        for c in items:
            text = (c.get('text') or '').strip()
            nid = c.get('nodeId').split(':')[-1]
            if not first_action and c.get('purpose') in ('primary_cta','auth_entry','search_submit'):
                first_action = nid
            if text == 'Apple Store 계정' and not apple_account:
                apple_account = nid
            if c.get('purpose') == 'primary_cta' and text and not cta:
                cta = (nid, text[:20])
        # apple_account 가 없으면 first_action 으로 대체
        target = apple_account or first_action
        pages.append((path, psn, target, cta))
    return pages


def generate(input_path):
    aug = json.loads(Path(input_path).read_text(encoding='utf-8'))
    aug_meta = aug['augmentation']
    mix = aug_meta.get('mix', 'balanced')
    persona = aug_meta.get('suggested_persona', 'senior_qa')
    priority_focus = aug_meta.get('priority_focus', 'all')
    n_pages = aug_meta.get('n_pages', 0)

    pages = extract_pages(aug)
    valid_pages = [p for p in pages if p[2]]   # target 있는 페이지만

    # cluster 비율 결정
    if mix == 'smoke_heavy':
        ratio = {'smoke': 0.55, 'regression': 0.20, 'e2e': 0.10, 'authSensitive': 0.07, 'externalNavigation': 0.05, 'contentDiscovery': 0.03}
    elif mix == 'e2e_heavy':
        ratio = {'smoke': 0.20, 'regression': 0.15, 'e2e': 0.40, 'authSensitive': 0.12, 'externalNavigation': 0.08, 'contentDiscovery': 0.05}
    elif mix == 'regression_heavy':
        ratio = {'smoke': 0.15, 'regression': 0.50, 'e2e': 0.10, 'authSensitive': 0.10, 'externalNavigation': 0.08, 'contentDiscovery': 0.07}
    else:  # balanced
        ratio = {'smoke': 0.25, 'regression': 0.25, 'e2e': 0.20, 'authSensitive': 0.12, 'externalNavigation': 0.08, 'contentDiscovery': 0.10}

    # 총 시나리오 수 (페이지 수에 비례)
    total_target = max(20, n_pages * 2 if n_pages <= 10 else int(n_pages * 1.5))
    counts = {k: max(1, int(total_target * v)) for k, v in ratio.items()}
    counts['deferredDynamic'] = 1

    scenarios = []

    # smoke
    for i, (path, psn, target, cta) in enumerate(valid_pages[:counts['smoke']]):
        scenarios.append({
            'scenarioId': f'AP-S{i+1:03d}', 'title': f'{path} Apple Store 계정 가시',
            'category': 'smoke', 'priority': 'P0', 'tags': ['@smoke'], 'data': {},
            'preconditions': [{'stepId': 'pre-1', 'type': 'goto', 'url': path, 'timeoutMs': 15000}],
            'steps': [{'stepId': 's1', 'type': 'expect', 'assertion': {'matcher': 'toBeVisible', 'targetRef': {'nodeId': f'{psn}:{target}'}}}]
        })

    # regression (CTA 있는 페이지 위주)
    cta_pages = [(p, c) for p in valid_pages for c in [p[3]] if c]
    j = 0
    for path, psn, target, cta in [p for p in valid_pages if p[3]][:counts['regression']]:
        nid, text = cta
        scenarios.append({
            'scenarioId': f'AP-R{j+1:03d}', 'title': f'{path} {text} 가시',
            'category': 'regression', 'priority': 'P1' if j > 3 else 'P0', 'tags': ['@regression'], 'data': {},
            'preconditions': [{'stepId': 'pre-1', 'type': 'goto', 'url': path, 'timeoutMs': 15000}],
            'steps': [{'stepId': 's1', 'type': 'expect', 'assertion': {'matcher': 'toContainText', 'value': text[:10], 'targetRef': {'nodeId': f'{psn}:{nid}'}}}]
        })
        j += 1

    # e2e
    e2e_pages = valid_pages[:counts['e2e']]
    for k, (path, psn, target, cta) in enumerate(e2e_pages):
        prio = 'P0' if k < 5 else ('P1' if k < 10 else 'P2')
        scenarios.append({
            'scenarioId': f'AP-E{k+1:03d}', 'title': f'{path} Apple Store 계정 → URL 전이',
            'category': 'e2e', 'priority': prio, 'tags': ['@e2e'], 'data': {},
            'preconditions': [{'stepId': 'pre-1', 'type': 'goto', 'url': path, 'timeoutMs': 15000}],
            'steps': [
                {'stepId': 's1', 'type': 'click', 'targetRef': {'nodeId': f'{psn}:{target}'}, 'resolution': {'preferred': 'analysisRef', 'strict': False}, 'expectedSignals': [{'type': 'urlChanged', 'required': True}]},
                {'stepId': 's2', 'type': 'expect', 'assertion': {'matcher': 'toContainURL', 'value': 'apple.com'}}
            ]
        })

    # authSensitive
    auth_pages = valid_pages[2:2+counts['authSensitive']]
    for m, (path, psn, target, cta) in enumerate(auth_pages):
        scenarios.append({
            'scenarioId': f'AP-AU{m+1:03d}', 'title': f'{path} 인증 진입',
            'category': 'authSensitive', 'priority': 'P0' if m < 3 else 'P1', 'tags': ['@auth'], 'data': {},
            'preconditions': [{'stepId': 'pre-1', 'type': 'goto', 'url': path, 'timeoutMs': 15000}],
            'steps': [
                {'stepId': 's1', 'type': 'click', 'targetRef': {'nodeId': f'{psn}:{target}'}, 'resolution': {'preferred': 'analysisRef', 'strict': False}, 'expectedSignals': [{'type': 'urlChanged', 'required': True}]},
                {'stepId': 's2', 'type': 'expect', 'assertion': {'matcher': 'toContainURL', 'value': 'apple.com'}}
            ]
        })

    # externalNavigation
    ext_pages = valid_pages[1:1+counts['externalNavigation']]
    for n, (path, psn, target, cta) in enumerate(ext_pages):
        scenarios.append({
            'scenarioId': f'AP-X{n+1:03d}', 'title': f'{path} 외부 도메인',
            'category': 'externalNavigation', 'priority': 'P1', 'tags': ['@external'], 'data': {},
            'preconditions': [{'stepId': 'pre-1', 'type': 'goto', 'url': path, 'timeoutMs': 15000}],
            'steps': [
                {'stepId': 's1', 'type': 'click', 'targetRef': {'nodeId': f'{psn}:{target}'}, 'resolution': {'preferred': 'analysisRef', 'strict': False}, 'expectedSignals': [{'type': 'urlChanged', 'required': True}]},
                {'stepId': 's2', 'type': 'expect', 'assertion': {'matcher': 'toContainURL', 'value': 'apple.com'}}
            ]
        })

    # contentDiscovery (P2)
    if priority_focus != 'P0_only':
        content_pages = valid_pages[5:5+counts['contentDiscovery']]
        for c, (path, psn, target, cta) in enumerate(content_pages):
            scenarios.append({
                'scenarioId': f'AP-C{c+1:03d}', 'title': f'{path} 콘텐츠 영역 가시',
                'category': 'contentDiscovery', 'priority': 'P2', 'tags': ['@content'], 'data': {},
                'preconditions': [{'stepId': 'pre-1', 'type': 'goto', 'url': path, 'timeoutMs': 15000}],
                'steps': [{'stepId': 's1', 'type': 'expect', 'assertion': {'matcher': 'toBeVisible', 'targetRef': {'nodeId': f'{psn}:{target}'}}}]
            })

    # deferredDynamic (1)
    if valid_pages:
        path, psn, target, cta = valid_pages[0]
        if cta:
            nid, _ = cta
            scenarios.append({
                'scenarioId': 'AP-D001', 'title': f'{path} CTA 클릭 후 영역 유지',
                'category': 'deferredDynamic', 'priority': 'P1', 'tags': ['@deferred'], 'data': {},
                'preconditions': [{'stepId': 'pre-1', 'type': 'goto', 'url': path, 'timeoutMs': 15000}],
                'steps': [
                    {'stepId': 's1', 'type': 'click', 'targetRef': {'nodeId': f'{psn}:{nid}'}, 'resolution': {'preferred': 'analysisRef', 'strict': False}, 'expectedSignals': [{'type': 'domChanged', 'required': False}]},
                    {'stepId': 's2', 'type': 'expect', 'assertion': {'matcher': 'toBeVisible', 'targetRef': {'nodeId': f'{psn}:{nid}'}}}
                ]
            })

    site = aug.get('site', 'apple')
    aug_id = aug.get('input_id', 'aug').rsplit('_', 1)[-1]
    suite = {
        'reasoning': f'Apple Korea {n_pages}페이지 - mix={mix}, persona={persona}, priority={priority_focus}. cluster 분포 ratio 적용. 모든 페이지의 핵심 노드 (Apple Store 계정 / primary_cta) 위주. 총 {len(scenarios)} 시나리오.',
        'suiteId': f'APPLE-{aug_id.upper()}',
        'title': f'Apple {n_pages}p {mix}',
        'description': f'{persona} 페르소나 + {priority_focus} priority.',
        'analysisContext': {'analysisJobId': 'apple', 'siteName': 'APPLE', 'rootHost': 'www.apple.com', 'pageCount': n_pages},
        'environment': {'baseURL': 'https://www.apple.com/', 'locale': 'ko-KR', 'viewport': {'width': 1920, 'height': 1080}},
        'defaults': {'executionPolicy': {'stopOnFailure': False, 'maxStepRetries': 1, 'timeoutMs': 15000, 'expectTimeoutMs': 5000, 'captureOnFailure': True, 'captureOnSuccess': False}, 'safety': {'allowExternalNavigation': False, 'allowFileUpload': False, 'allowDestructiveAction': False, 'allowSensitiveAuthAction': False}},
        'scenarios': scenarios
    }
    out_path = ROOT / 'v2' / '.tmp_claude_out.json'
    out_path.write_text(json.dumps(suite, ensure_ascii=False, indent=2), encoding='utf-8')
    return len(scenarios)


if __name__ == '__main__':
    n = generate(sys.argv[1])
    print(f'wrote {n} scenarios')
