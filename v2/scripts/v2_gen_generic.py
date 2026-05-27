"""범용 시나리오 suite generator — 어떤 사이트의 augmented input 도 처리.

각 페이지의 actionCandidates 에서 카테고리별로 핵심 노드 추출 후
augmentation hint (mix/persona/priority) 에 맞춰 시나리오 생성.

usage:
  python v2_gen_generic.py <input_path>
"""
from __future__ import annotations
import json, sys, re
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[2]


def extract_page_nodes(pb):
    """한 페이지에서 카테고리별 핵심 nodeId 추출."""
    psn = pb['artifactSafeName']
    path = pb.get('normalizedPath') or '/'
    url = pb.get('url') or ''
    items = (pb.get('actionCandidates') or [])
    assertions = (pb.get('assertionTargets') or [])

    out = {
        'psn': psn, 'path': path, 'url': url,
        'login': [], 'search_input': None, 'search_btn': None,
        'cta': [], 'nav': [], 'external': [], 'detail_link': [],
        'tab': [], 'first_action': None,
        'assertions': [],
    }
    for c in items:
        if not isinstance(c, dict): continue
        nid = c.get('nodeId')
        if not nid or ':' not in nid: continue
        local = nid.split(':')[-1]
        cat = c.get('category')
        pur = c.get('purpose')
        text = (c.get('text') or '').strip()
        target_url = c.get('targetUrl') or ''
        ah = c.get('assertionHints') or []

        if not out['first_action']:
            out['first_action'] = (local, text)

        if cat == 'login':
            out['login'].append((local, text, target_url))
        elif cat == 'search':
            if pur == 'search_input' and not out['search_input']:
                out['search_input'] = (local, text)
            elif pur == 'search_submit' and not out['search_btn']:
                out['search_btn'] = (local, text)
        elif pur == 'primary_cta' and text:
            out['cta'].append((local, text))
        elif pur == 'global_nav' and text:
            out['nav'].append((local, text))
        elif pur == 'external_link':
            out['external'].append((local, text, target_url))
        elif pur == 'detail_link':
            out['detail_link'].append((local, text, target_url))
        elif cat == 'tab':
            out['tab'].append((local, text))

    for a in assertions:
        if not isinstance(a, dict): continue
        nid = a.get('nodeId')
        text = (a.get('text') or '').strip()
        if nid and ':' in nid and text:
            out['assertions'].append((nid.split(':')[-1], text))

    return out


def derive_root_host(pages):
    """첫 번째 페이지의 url 에서 rootHost 추출."""
    for pg in pages:
        u = pg.get('url') or ''
        m = re.match(r'https?://([^/]+)', u)
        if m: return m.group(1)
    return ''


def derive_site_token(host):
    """rootHost → URL 검증용 토큰. www. 제거 + 첫 두 segment."""
    if not host: return ''
    h = host.replace('www.', '')
    return h


def gen_smoke(page_data, idx):
    """페이지에서 smoke 시나리오 1개 생성 (가시 검증)."""
    psn = page_data['psn']
    path = page_data['path']
    target = None
    text_check = None
    if page_data['login']:
        target = page_data['login'][0][0]; text_check = page_data['login'][0][1]
    elif page_data['cta']:
        target = page_data['cta'][0][0]; text_check = page_data['cta'][0][1]
    elif page_data['search_btn']:
        target = page_data['search_btn'][0]
    elif page_data['first_action']:
        target = page_data['first_action'][0]
    if not target: return None
    return {
        'scenarioId': f'GEN-S{idx:03d}', 'title': f'{path} 진입 후 핵심 요소 가시',
        'category': 'smoke', 'priority': 'P0', 'tags': ['@smoke'], 'data': {},
        'preconditions': [{'stepId': 'pre-1', 'type': 'goto', 'url': path, 'timeoutMs': 15000}],
        'steps': [{'stepId': 's1', 'type': 'expect', 'assertion': {'matcher': 'toBeVisible', 'targetRef': {'nodeId': f'{psn}:{target}'}}}]
    }


def gen_regression_cta(page_data, idx):
    psn = page_data['psn']; path = page_data['path']
    if not page_data['cta']: return None
    nid, text = page_data['cta'][0]
    return {
        'scenarioId': f'GEN-R{idx:03d}', 'title': f'{path} {text[:20]} 가시',
        'category': 'regression', 'priority': 'P1', 'tags': ['@regression'], 'data': {},
        'preconditions': [{'stepId': 'pre-1', 'type': 'goto', 'url': path, 'timeoutMs': 15000}],
        'steps': [{'stepId': 's1', 'type': 'expect', 'assertion': {'matcher': 'toContainText', 'value': text[:8], 'targetRef': {'nodeId': f'{psn}:{nid}'}}}]
    }


def gen_e2e_search(page_data, idx, site_token):
    psn = page_data['psn']; path = page_data['path']
    if not page_data['search_input'] or not page_data['search_btn']: return None
    inp_nid = page_data['search_input'][0]
    btn_nid = page_data['search_btn'][0]
    keywords = ['테스트', '추천', '인기', '신상품', '할인', '베스트']
    kw = keywords[idx % len(keywords)]
    return {
        'scenarioId': f'GEN-E{idx:03d}', 'title': f'{path} 검색 → 결과 URL',
        'category': 'e2e', 'priority': 'P0' if idx <= 3 else 'P1', 'tags': ['@e2e', '@search'], 'data': {'keyword': kw},
        'preconditions': [{'stepId': 'pre-1', 'type': 'goto', 'url': path, 'timeoutMs': 15000}],
        'steps': [
            {'stepId': 's1', 'type': 'fill', 'targetRef': {'nodeId': f'{psn}:{inp_nid}'}, 'resolution': {'preferred': 'analysisRef', 'strict': False}, 'input': {'valueTemplate': '${data.keyword}'}},
            {'stepId': 's2', 'type': 'click', 'targetRef': {'nodeId': f'{psn}:{btn_nid}'}, 'resolution': {'preferred': 'analysisRef', 'strict': False}, 'expectedSignals': [{'type': 'urlChanged', 'required': True}]},
            {'stepId': 's3', 'type': 'expect', 'assertion': {'matcher': 'toContainURL', 'value': site_token or '/'}}
        ]
    }


def gen_e2e_click(page_data, idx, site_token):
    """e2e: cta/nav/login 클릭 → URL"""
    psn = page_data['psn']; path = page_data['path']
    target = None; text = ''
    if page_data['cta']:
        target = page_data['cta'][0]
    elif page_data['login']:
        target = page_data['login'][0][:2]
    elif page_data['nav']:
        target = page_data['nav'][0]
    if not target: return None
    nid, text = target
    return {
        'scenarioId': f'GEN-E{idx:03d}', 'title': f'{path} {text[:15] or "CTA"} 클릭 → URL 전이',
        'category': 'e2e', 'priority': 'P1', 'tags': ['@e2e'], 'data': {},
        'preconditions': [{'stepId': 'pre-1', 'type': 'goto', 'url': path, 'timeoutMs': 15000}],
        'steps': [
            {'stepId': 's1', 'type': 'click', 'targetRef': {'nodeId': f'{psn}:{nid}'}, 'resolution': {'preferred': 'analysisRef', 'strict': False}, 'expectedSignals': [{'type': 'urlChanged', 'required': False}]},
            {'stepId': 's2', 'type': 'expect', 'assertion': {'matcher': 'toContainURL', 'value': site_token or '/'}}
        ]
    }


def gen_auth(page_data, idx, site_token):
    psn = page_data['psn']; path = page_data['path']
    if not page_data['login']: return None
    nid, text, _ = page_data['login'][0]
    return {
        'scenarioId': f'GEN-AU{idx:03d}', 'title': f'{path} 인증 진입',
        'category': 'authSensitive', 'priority': 'P0' if idx <= 3 else 'P1', 'tags': ['@auth'], 'data': {},
        'preconditions': [{'stepId': 'pre-1', 'type': 'goto', 'url': path, 'timeoutMs': 15000}],
        'steps': [
            {'stepId': 's1', 'type': 'click', 'targetRef': {'nodeId': f'{psn}:{nid}'}, 'resolution': {'preferred': 'analysisRef', 'strict': False}, 'expectedSignals': [{'type': 'urlChanged', 'required': True}]},
            {'stepId': 's2', 'type': 'expect', 'assertion': {'matcher': 'toContainURL', 'value': site_token or '/'}}
        ]
    }


def gen_external(page_data, idx):
    psn = page_data['psn']; path = page_data['path']
    if not page_data['external']: return None
    nid, text, target_url = page_data['external'][0]
    # target host
    m = re.match(r'https?://([^/]+)', target_url or '')
    target_host = m.group(1) if m else ''
    val = target_host.replace('www.', '').split('.')[0] if target_host else 'http'
    return {
        'scenarioId': f'GEN-X{idx:03d}', 'title': f'{path} {text[:15] or "외부"} → 외부 도메인',
        'category': 'externalNavigation', 'priority': 'P1', 'tags': ['@external'], 'data': {},
        'preconditions': [{'stepId': 'pre-1', 'type': 'goto', 'url': path, 'timeoutMs': 15000}],
        'steps': [
            {'stepId': 's1', 'type': 'click', 'targetRef': {'nodeId': f'{psn}:{nid}'}, 'resolution': {'preferred': 'analysisRef', 'strict': False}, 'expectedSignals': [{'type': 'urlChanged', 'required': True}]},
            {'stepId': 's2', 'type': 'expect', 'assertion': {'matcher': 'toContainURL', 'value': val}}
        ]
    }


def gen_content(page_data, idx):
    psn = page_data['psn']; path = page_data['path']
    if not page_data['assertions']:
        # fallback: detail_link
        if page_data['detail_link']:
            nid, text, _ = page_data['detail_link'][0]
            return {
                'scenarioId': f'GEN-C{idx:03d}', 'title': f'{path} {text[:15]} 콘텐츠 가시',
                'category': 'contentDiscovery', 'priority': 'P2', 'tags': ['@content'], 'data': {},
                'preconditions': [{'stepId': 'pre-1', 'type': 'goto', 'url': path, 'timeoutMs': 15000}],
                'steps': [{'stepId': 's1', 'type': 'expect', 'assertion': {'matcher': 'toBeVisible', 'targetRef': {'nodeId': f'{psn}:{nid}'}}}]
            }
        return None
    nid, text = page_data['assertions'][0]
    return {
        'scenarioId': f'GEN-C{idx:03d}', 'title': f'{path} 콘텐츠 영역 가시',
        'category': 'contentDiscovery', 'priority': 'P2', 'tags': ['@content'], 'data': {},
        'preconditions': [{'stepId': 'pre-1', 'type': 'goto', 'url': path, 'timeoutMs': 15000}],
        'steps': [{'stepId': 's1', 'type': 'expect', 'assertion': {'matcher': 'toContainText', 'value': text[:8], 'targetRef': {'nodeId': f'{psn}:{nid}'}}}]
    }


def gen_deferred(page_data, idx):
    psn = page_data['psn']; path = page_data['path']
    target = None
    if page_data['tab']: target = page_data['tab'][0]
    elif page_data['cta']: target = page_data['cta'][0]
    if not target: return None
    nid, text = target
    return {
        'scenarioId': f'GEN-D{idx:03d}', 'title': f'{path} {text[:15] or "동적"} 토글 deferred',
        'category': 'deferredDynamic', 'priority': 'P1', 'tags': ['@deferred'], 'data': {},
        'preconditions': [{'stepId': 'pre-1', 'type': 'goto', 'url': path, 'timeoutMs': 15000}],
        'steps': [
            {'stepId': 's1', 'type': 'click', 'targetRef': {'nodeId': f'{psn}:{nid}'}, 'resolution': {'preferred': 'analysisRef', 'strict': False}, 'expectedSignals': [{'type': 'domChanged', 'required': False}]},
            {'stepId': 's2', 'type': 'expect', 'assertion': {'matcher': 'toBeVisible', 'targetRef': {'nodeId': f'{psn}:{nid}'}}}
        ]
    }


def generate(input_path):
    aug = json.loads(Path(input_path).read_text(encoding='utf-8'))
    aug_meta = aug['augmentation']
    mix = aug_meta.get('mix', 'balanced')
    persona = aug_meta.get('suggested_persona', 'senior_qa')
    priority_focus = aug_meta.get('priority_focus', 'all')
    n_pages = aug_meta.get('n_pages', 0)

    pageBriefs = aug['analysis_summary'].get('pageBriefs') or []
    pages = [extract_page_nodes(pb) for pb in pageBriefs]
    pages = [p for p in pages if p['first_action']]   # 사용 가능한 페이지만

    root_host = derive_root_host(pageBriefs)
    site_token = derive_site_token(root_host)

    # cluster 비율
    if mix == 'smoke_heavy':
        ratio = {'smoke': 0.55, 'regression': 0.20, 'e2e': 0.10, 'authSensitive': 0.07, 'externalNavigation': 0.05, 'contentDiscovery': 0.03}
    elif mix == 'e2e_heavy':
        ratio = {'smoke': 0.20, 'regression': 0.15, 'e2e': 0.40, 'authSensitive': 0.12, 'externalNavigation': 0.08, 'contentDiscovery': 0.05}
    elif mix == 'regression_heavy':
        ratio = {'smoke': 0.15, 'regression': 0.50, 'e2e': 0.10, 'authSensitive': 0.10, 'externalNavigation': 0.08, 'contentDiscovery': 0.07}
    else:
        ratio = {'smoke': 0.25, 'regression': 0.25, 'e2e': 0.20, 'authSensitive': 0.12, 'externalNavigation': 0.08, 'contentDiscovery': 0.10}

    # 총 시나리오
    total_target = max(15, n_pages * 2 if n_pages <= 10 else int(n_pages * 1.5))
    counts = {k: max(1, int(total_target * v)) for k, v in ratio.items()}
    counts['deferredDynamic'] = 1

    scenarios = []

    # smoke
    for i, pg in enumerate(pages[:counts['smoke']]):
        s = gen_smoke(pg, i+1)
        if s: scenarios.append(s)

    # regression
    j = 1
    for pg in pages:
        if j > counts['regression']: break
        s = gen_regression_cta(pg, j)
        if s: scenarios.append(s); j += 1

    # e2e
    k = 1
    # 검색 가능한 페이지 우선
    for pg in pages:
        if k > counts['e2e']: break
        s = gen_e2e_search(pg, k, site_token)
        if s: scenarios.append(s); k += 1
    # 부족하면 click e2e
    for pg in pages:
        if k > counts['e2e']: break
        s = gen_e2e_click(pg, k, site_token)
        if s: scenarios.append(s); k += 1

    # auth
    m = 1
    for pg in pages:
        if m > counts['authSensitive']: break
        s = gen_auth(pg, m, site_token)
        if s: scenarios.append(s); m += 1

    # external
    n = 1
    for pg in pages:
        if n > counts['externalNavigation']: break
        s = gen_external(pg, n)
        if s: scenarios.append(s); n += 1

    # content
    if priority_focus != 'P0_only':
        c = 1
        for pg in pages:
            if c > counts['contentDiscovery']: break
            sc = gen_content(pg, c)
            if sc: scenarios.append(sc); c += 1

    # deferred
    if pages:
        dd = gen_deferred(pages[0], 1)
        if dd: scenarios.append(dd)

    aug_id = aug.get('input_id', 'aug').rsplit('_', 1)[-1]
    site = aug.get('site', 'site').upper()
    suite = {
        'reasoning': f'{site} {n_pages}페이지 - mix={mix}, persona={persona}, priority={priority_focus}, root_host={root_host}. 페이지별 카테고리 노드 (login/search/cta/external) 추출 후 cluster 분포 적용. 총 {len(scenarios)} 시나리오.',
        'suiteId': f'{site}-{aug_id.upper()}',
        'title': f'{site} {n_pages}p {mix}',
        'description': f'{persona} 페르소나, {priority_focus} priority',
        'analysisContext': {'analysisJobId': site.lower(), 'siteName': site, 'rootHost': root_host, 'pageCount': n_pages},
        'environment': {'baseURL': f'https://{root_host}/' if root_host else 'https://example.com/', 'locale': 'ko-KR', 'viewport': {'width': 1920, 'height': 1080}},
        'defaults': {'executionPolicy': {'stopOnFailure': False, 'maxStepRetries': 1, 'timeoutMs': 15000, 'expectTimeoutMs': 5000, 'captureOnFailure': True, 'captureOnSuccess': False}, 'safety': {'allowExternalNavigation': False, 'allowFileUpload': False, 'allowDestructiveAction': False, 'allowSensitiveAuthAction': False}},
        'scenarios': scenarios
    }
    out = ROOT / 'v2' / '.tmp_claude_out.json'
    out.write_text(json.dumps(suite, ensure_ascii=False, indent=2), encoding='utf-8')
    return len(scenarios)


if __name__ == '__main__':
    n = generate(sys.argv[1])
    print(f'wrote {n} scenarios')
