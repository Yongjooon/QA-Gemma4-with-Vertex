from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "generalSenario.json"


CATEGORY_ORDER = [
    "page_load_and_refresh",
    "navigation_and_links",
    "buttons_and_cta",
    "forms_and_inputs",
    "validation_and_feedback",
    "search_filter_and_sort",
    "content_lists_and_tables",
    "overlays_and_interactions",
    "auth_and_session",
    "responsive_and_layout",
    "accessibility_and_i18n",
    "resilience_and_recovery",
]


PREFIX = {
    "page_load_and_refresh": "LOAD",
    "navigation_and_links": "NAV",
    "buttons_and_cta": "BTN",
    "forms_and_inputs": "FORM",
    "validation_and_feedback": "VAL",
    "search_filter_and_sort": "SRCH",
    "content_lists_and_tables": "LIST",
    "overlays_and_interactions": "OVR",
    "auth_and_session": "AUTH",
    "responsive_and_layout": "RESP",
    "accessibility_and_i18n": "A11Y",
    "resilience_and_recovery": "RESI",
}


TOPICS: dict[str, list[dict[str, object]]] = {
    "page_load_and_refresh": [
        {"title": "장시간 백그라운드 탭 복귀", "priority": "P2", "tags": ["@visibilitychange", "@refresh", "@stability"]},
        {"title": "느린 이미지 로드 상태", "priority": "P2", "tags": ["@image", "@loading", "@ux"]},
        {"title": "리다이렉트 포함 딥링크 진입", "priority": "P1", "tags": ["@redirect", "@routing", "@smoke"]},
        {"title": "하이드레이션 직후 UI 일치성", "priority": "P2", "tags": ["@hydration", "@render", "@visual"]},
        {"title": "핵심 리소스 재시도 후 복구", "priority": "P1", "tags": ["@retry", "@recovery", "@resilience"]},
        {"title": "자동 새로고침이 있는 화면", "priority": "P2", "tags": ["@autorefresh", "@dashboard", "@state"]},
        {"title": "웹폰트 지연 로드 상황", "priority": "P3", "tags": ["@font", "@visual", "@performance"]},
        {"title": "버전 엇갈린 캐시 조합", "priority": "P2", "tags": ["@deploy", "@cache", "@resilience"]},
        {"title": "브라우저 탭 복제 후 재진입", "priority": "P3", "tags": ["@multitab", "@session", "@stability"]},
        {"title": "세션 복원으로 열린 탭", "priority": "P2", "tags": ["@restore", "@session", "@recovery"]},
        {"title": "임베디드 프레임 로드", "priority": "P3", "tags": ["@embed", "@layout", "@scroll"]},
        {"title": "브라우저 언어가 다른 초기 진입", "priority": "P2", "tags": ["@locale", "@load", "@i18n"]},
        {"title": "권한 요청 팝업 동반 첫 진입", "priority": "P2", "tags": ["@permission", "@popup", "@ux"]},
        {"title": "대용량 리스트 포함 첫 렌더", "priority": "P2", "tags": ["@performance", "@list", "@interaction"]},
        {"title": "초기 계측 이벤트 발화 품질", "priority": "P3", "tags": ["@analytics", "@load", "@quality"]},
    ],
    "navigation_and_links": [
        {"title": "현재 활성 메뉴 표시", "priority": "P2", "tags": ["@navigation", "@state", "@visual"]},
        {"title": "새 창 링크 안내와 동작", "priority": "P2", "tags": ["@external", "@a11y", "@security"]},
        {"title": "사이드바 축소와 확장", "priority": "P2", "tags": ["@sidebar", "@layout", "@navigation"]},
        {"title": "링크 라벨과 목적지 의미 일치", "priority": "P3", "tags": ["@content", "@link", "@ux"]},
        {"title": "내부 링크 SPA 라우팅", "priority": "P2", "tags": ["@routing", "@spa", "@performance"]},
        {"title": "반응형 메뉴 항목 누락 여부", "priority": "P2", "tags": ["@navigation", "@responsive", "@regression"]},
        {"title": "해시 라우팅 혼합 이동", "priority": "P3", "tags": ["@routing", "@anchor", "@history"]},
        {"title": "보호 링크 리다이렉트 UX", "priority": "P1", "tags": ["@navigation", "@auth", "@security"]},
        {"title": "탭 이동 후 스크롤 보존", "priority": "P2", "tags": ["@scroll", "@navigation", "@ux"]},
        {"title": "터치 환경 링크 정확도", "priority": "P1", "tags": ["@mobile", "@link", "@touch"]},
        {"title": "내부 진입 시 정보 구조 이해", "priority": "P3", "tags": ["@deeplink", "@navigation", "@seo"]},
        {"title": "우클릭과 일반 클릭 일관성", "priority": "P3", "tags": ["@link", "@browser", "@ux"]},
        {"title": "상단 이동 버튼 유효성", "priority": "P2", "tags": ["@scroll", "@navigation", "@button"]},
        {"title": "현재 페이지 링크 재클릭", "priority": "P3", "tags": ["@navigation", "@state", "@stability"]},
        {"title": "사이트맵과 전체 메뉴 동기화", "priority": "P3", "tags": ["@sitemap", "@navigation", "@coverage"]},
    ],
    "buttons_and_cta": [
        {"title": "스크롤 기반 고정 CTA 노출", "priority": "P2", "tags": ["@cta", "@scroll", "@ux"]},
        {"title": "버튼 라벨의 상태 반영", "priority": "P2", "tags": ["@button", "@state", "@feedback"]},
        {"title": "긴 버튼 문구 렌더링", "priority": "P2", "tags": ["@button", "@text", "@layout"]},
        {"title": "버튼 동작 후 포커스 유지", "priority": "P3", "tags": ["@button", "@keyboard", "@a11y"]},
        {"title": "카드 내 주 CTA와 보조 CTA 구분", "priority": "P3", "tags": ["@cta", "@card", "@visual"]},
        {"title": "자동 번역 후 버튼 레이아웃", "priority": "P3", "tags": ["@button", "@i18n", "@layout"]},
        {"title": "포인터 이탈 중 클릭 안전성", "priority": "P3", "tags": ["@button", "@interaction", "@safety"]},
        {"title": "아이콘 토글 버튼 상태 표현", "priority": "P2", "tags": ["@button", "@toggle", "@a11y"]},
        {"title": "비동기 완료 후 재활성화", "priority": "P1", "tags": ["@button", "@async", "@state"]},
        {"title": "여러 위치의 동일 CTA 일관성", "priority": "P2", "tags": ["@cta", "@consistency", "@regression"]},
        {"title": "숨겨진 버튼의 포커스 제외", "priority": "P2", "tags": ["@button", "@keyboard", "@a11y"]},
        {"title": "이탈 경고가 필요한 액션 버튼", "priority": "P2", "tags": ["@button", "@navigation", "@safety"]},
        {"title": "닫은 프로모션 CTA의 재등장 정책", "priority": "P3", "tags": ["@cta", "@banner", "@ux"]},
        {"title": "스크롤 트리거형 버튼 이동 정확도", "priority": "P3", "tags": ["@button", "@scroll", "@navigation"]},
        {"title": "권한 부족 CTA 표현 방식", "priority": "P1", "tags": ["@button", "@permission", "@ux"]},
    ],
    "forms_and_inputs": [
        {"title": "자동완성 제안과 입력 흐름", "priority": "P2", "tags": ["@autocomplete", "@input", "@ux"]},
        {"title": "비밀번호 관리자 자동채움", "priority": "P1", "tags": ["@autofill", "@form", "@auth"]},
        {"title": "숫자 스텝퍼 경계 제어", "priority": "P2", "tags": ["@stepper", "@number", "@boundary"]},
        {"title": "실시간 포맷팅 중 커서 안정성", "priority": "P1", "tags": ["@formatter", "@input", "@ux"]},
        {"title": "멀티라인 붙여넣기 처리", "priority": "P2", "tags": ["@textarea", "@paste", "@content"]},
        {"title": "업로드 선택 취소 후 재선택", "priority": "P2", "tags": ["@upload", "@form", "@state"]},
        {"title": "허용되지 않는 파일 형식 선택", "priority": "P1", "tags": ["@upload", "@validation", "@feedback"]},
        {"title": "드래그 앤 드롭 업로드 상태", "priority": "P2", "tags": ["@upload", "@dragdrop", "@visual"]},
        {"title": "Enter 제출 정책 분기", "priority": "P1", "tags": ["@form", "@keyboard", "@submit"]},
        {"title": "한 화면의 복수 폼 구분", "priority": "P2", "tags": ["@form", "@submit", "@layout"]},
        {"title": "readonly와 disabled 구분", "priority": "P3", "tags": ["@form", "@readonly", "@visual"]},
        {"title": "마스킹 입력의 복사 붙여넣기", "priority": "P2", "tags": ["@input", "@mask", "@paste"]},
        {"title": "도움말 문구와 검증 규칙 일치", "priority": "P2", "tags": ["@form", "@helptext", "@a11y"]},
        {"title": "긴 폼의 첫 오류 위치 이동", "priority": "P1", "tags": ["@form", "@validation", "@scroll"]},
        {"title": "폼 초기화 또는 취소의 안전장치", "priority": "P2", "tags": ["@form", "@reset", "@safety"]},
    ],
    "validation_and_feedback": [
        {"title": "비밀번호 정책 문구와 로직 일치", "priority": "P1", "tags": ["@validation", "@password", "@consistency"]},
        {"title": "실시간 검증과 제출 검증의 일관성", "priority": "P2", "tags": ["@validation", "@form", "@ux"]},
        {"title": "비동기 필드 검증의 로딩 상태", "priority": "P2", "tags": ["@validation", "@async", "@feedback"]},
        {"title": "오류 표현의 비색상 의존성", "priority": "P2", "tags": ["@validation", "@a11y", "@visual"]},
        {"title": "입력 가능하지만 저장 불가한 상태 설명", "priority": "P2", "tags": ["@validation", "@button", "@ux"]},
        {"title": "국가별 포맷 검증", "priority": "P2", "tags": ["@validation", "@i18n", "@format"]},
        {"title": "다건 서버 오류 표현", "priority": "P1", "tags": ["@validation", "@server", "@form"]},
        {"title": "경고와 치명 오류의 구분", "priority": "P2", "tags": ["@feedback", "@severity", "@ux"]},
        {"title": "성공 피드백과 실제 저장 결과 일치", "priority": "P1", "tags": ["@success", "@consistency", "@state"]},
        {"title": "동일 오류 메시지의 스택 관리", "priority": "P2", "tags": ["@feedback", "@toast", "@stability"]},
        {"title": "필드 오류와 상단 배너 오류 중복성", "priority": "P3", "tags": ["@validation", "@ux", "@content"]},
        {"title": "자동 보정된 입력값의 피드백", "priority": "P2", "tags": ["@validation", "@normalize", "@ux"]},
        {"title": "제출 직전 서버 오류의 수정 동선", "priority": "P1", "tags": ["@validation", "@server", "@recovery"]},
        {"title": "오류 복구 후 스타일 초기화", "priority": "P2", "tags": ["@validation", "@state", "@visual"]},
        {"title": "클라이언트와 서버 시간 차이 경계값", "priority": "P3", "tags": ["@validation", "@time", "@edgecase"]},
    ],
    "search_filter_and_sort": [
        {"title": "자동완성 키보드 탐색", "priority": "P2", "tags": ["@search", "@autocomplete", "@keyboard"]},
        {"title": "추천 검색어의 실행 정책", "priority": "P2", "tags": ["@search", "@suggestion", "@ux"]},
        {"title": "필터 패널 재열기 시 상태 보존", "priority": "P2", "tags": ["@filter", "@panel", "@state"]},
        {"title": "정렬 변경과 페이지 번호 정책", "priority": "P2", "tags": ["@sort", "@pagination", "@ux"]},
        {"title": "가격 범위 슬라이더와 입력 동기화", "priority": "P2", "tags": ["@filter", "@range", "@form"]},
        {"title": "긴 필터 패널의 적용 버튼 접근성", "priority": "P3", "tags": ["@filter", "@mobile", "@ux"]},
        {"title": "광고와 실제 검색 결과의 구분", "priority": "P3", "tags": ["@search", "@content", "@ux"]},
        {"title": "다국어 혼합 검색 입력", "priority": "P2", "tags": ["@search", "@i18n", "@encoding"]},
        {"title": "대량 검색 결과의 스크롤 성능", "priority": "P2", "tags": ["@search", "@performance", "@list"]},
        {"title": "URL query와 필터 칩 일치", "priority": "P2", "tags": ["@search", "@url", "@state"]},
        {"title": "복수 선택 필터의 해제 순서", "priority": "P2", "tags": ["@filter", "@chip", "@regression"]},
        {"title": "검색어 clear 버튼 동작", "priority": "P2", "tags": ["@search", "@input", "@ux"]},
        {"title": "자동 검색 요청의 debounce 품질", "priority": "P3", "tags": ["@search", "@performance", "@api"]},
        {"title": "필터가 없는 빈 카테고리 화면", "priority": "P2", "tags": ["@search", "@empty", "@layout"]},
        {"title": "상세 진입 후 검색 맥락 복귀", "priority": "P1", "tags": ["@search", "@history", "@ux"]},
    ],
    "content_lists_and_tables": [
        {"title": "행의 hover 선택 비활성 상태 구분", "priority": "P3", "tags": ["@table", "@visual", "@state"]},
        {"title": "컬럼 숨김 노출 설정", "priority": "P2", "tags": ["@table", "@preference", "@layout"]},
        {"title": "항목 삭제 후 목록 재배치", "priority": "P2", "tags": ["@list", "@mutation", "@ux"]},
        {"title": "긴 메타 정보를 가진 카드 그리드", "priority": "P3", "tags": ["@card", "@grid", "@layout"]},
        {"title": "실시간 데이터 갱신 후 정렬 유지", "priority": "P2", "tags": ["@list", "@state", "@autorefresh"]},
        {"title": "행 확장 기능의 높이 계산", "priority": "P2", "tags": ["@table", "@expand", "@interaction"]},
        {"title": "대량 선택과 일괄 액션 바", "priority": "P2", "tags": ["@list", "@selection", "@data"]},
        {"title": "고정 컬럼과 가로 스크롤 정렬", "priority": "P2", "tags": ["@table", "@scroll", "@layout"]},
        {"title": "리스트 항목의 키보드 탐색", "priority": "P2", "tags": ["@list", "@keyboard", "@a11y"]},
        {"title": "혼합 카드 타입의 일관된 상호작용", "priority": "P3", "tags": ["@card", "@consistency", "@ux"]},
        {"title": "긴 숫자 ID의 표시와 복사", "priority": "P3", "tags": ["@table", "@copy", "@data"]},
        {"title": "정렬 가능 헤더의 명확한 표현", "priority": "P2", "tags": ["@table", "@sort", "@visual"]},
        {"title": "자동 갱신 중 읽던 행 추적 가능성", "priority": "P2", "tags": ["@list", "@refresh", "@ux"]},
        {"title": "부분 결손 데이터를 가진 카드", "priority": "P2", "tags": ["@card", "@fallback", "@resilience"]},
        {"title": "행 또는 카드별 보조 액션 메뉴 연결", "priority": "P1", "tags": ["@list", "@menu", "@regression"]},
    ],
    "overlays_and_interactions": [
        {"title": "모달 상태의 뒤로가기 정책", "priority": "P2", "tags": ["@modal", "@history", "@routing"]},
        {"title": "중첩 모달 또는 시트 닫힘 순서", "priority": "P3", "tags": ["@modal", "@overlay", "@state"]},
        {"title": "드롭다운의 화면 경계 방향 전환", "priority": "P2", "tags": ["@dropdown", "@layout", "@responsive"]},
        {"title": "긴 툴팁 내용의 줄바꿈과 배치", "priority": "P3", "tags": ["@tooltip", "@visual", "@layout"]},
        {"title": "캐러셀 자동재생과 사용자 제어권", "priority": "P3", "tags": ["@carousel", "@autoplay", "@ux"]},
        {"title": "스크롤 이후 컨텍스트 메뉴 위치", "priority": "P2", "tags": ["@menu", "@scroll", "@layout"]},
        {"title": "오버레이 내부 스크롤 체이닝", "priority": "P2", "tags": ["@overlay", "@scroll", "@mobile"]},
        {"title": "달력 팝오버와 입력 필드 연결", "priority": "P2", "tags": ["@picker", "@overlay", "@form"]},
        {"title": "여러 토스트의 누적 가독성", "priority": "P3", "tags": ["@toast", "@feedback", "@ux"]},
        {"title": "오버레이 열린 상태의 리사이즈", "priority": "P2", "tags": ["@overlay", "@responsive", "@layout"]},
        {"title": "키보드와 하단 액션 바의 공존", "priority": "P2", "tags": ["@mobile", "@overlay", "@form"]},
        {"title": "헤더 mega menu의 안정적 탐색", "priority": "P3", "tags": ["@menu", "@hover", "@ux"]},
        {"title": "코치마크와 가이드 투어의 방해 수준", "priority": "P3", "tags": ["@coachmark", "@overlay", "@ux"]},
        {"title": "단축키 기반 오버레이의 입력 충돌", "priority": "P3", "tags": ["@shortcut", "@overlay", "@keyboard"]},
        {"title": "파괴적 확인 대화상자의 닫힘 정책", "priority": "P2", "tags": ["@modal", "@safety", "@destructive"]},
    ],
    "auth_and_session": [
        {"title": "비밀번호 재설정 링크 동선", "priority": "P1", "tags": ["@auth", "@routing", "@ux"]},
        {"title": "로그인 실패 제한과 보안 안내", "priority": "P2", "tags": ["@auth", "@security", "@feedback"]},
        {"title": "2차 인증 재전송과 만료 시간", "priority": "P2", "tags": ["@auth", "@2fa", "@ux"]},
        {"title": "OTP 여러 칸 붙여넣기", "priority": "P2", "tags": ["@auth", "@otp", "@paste"]},
        {"title": "만료된 링크 또는 토큰 진입", "priority": "P1", "tags": ["@auth", "@token", "@recovery"]},
        {"title": "역할별 로그인 후 랜딩 경로", "priority": "P1", "tags": ["@auth", "@role", "@routing"]},
        {"title": "권한 없는 메뉴 노출 정책", "priority": "P1", "tags": ["@auth", "@permission", "@ux"]},
        {"title": "장시간 작업 중 세션 갱신", "priority": "P2", "tags": ["@auth", "@session", "@recovery"]},
        {"title": "공용 기기 보안 안내 문구", "priority": "P3", "tags": ["@auth", "@content", "@security"]},
        {"title": "로그인 후 뒤로가기 인증 화면 처리", "priority": "P2", "tags": ["@auth", "@history", "@security"]},
        {"title": "비밀번호 변경 후 세션 처리", "priority": "P2", "tags": ["@auth", "@session", "@security"]},
        {"title": "이메일 인증 전 제한 기능 범위", "priority": "P2", "tags": ["@auth", "@verification", "@permission"]},
        {"title": "캡차 또는 봇 방지 실패 복구", "priority": "P3", "tags": ["@auth", "@captcha", "@recovery"]},
        {"title": "로그인 직후 프로필 UI 갱신", "priority": "P2", "tags": ["@auth", "@profile", "@state"]},
        {"title": "계정 전환 기능의 명확성", "priority": "P3", "tags": ["@auth", "@account-switch", "@ux"]},
    ],
    "responsive_and_layout": [
        {"title": "브레이크포인트별 카드 열 수 전환", "priority": "P2", "tags": ["@responsive", "@grid", "@layout"]},
        {"title": "작은 화면의 긴 배지와 칩", "priority": "P2", "tags": ["@responsive", "@chip", "@text"]},
        {"title": "모바일에서 테이블의 카드형 전환", "priority": "P2", "tags": ["@responsive", "@table", "@mobile"]},
        {"title": "작은 화면의 사이드 패널 전체화면 전환", "priority": "P2", "tags": ["@responsive", "@panel", "@overlay"]},
        {"title": "반응형 이미지 비율 유지", "priority": "P2", "tags": ["@responsive", "@image", "@visual"]},
        {"title": "절대 위치 요소의 폼 가림 여부", "priority": "P1", "tags": ["@responsive", "@layout", "@form"]},
        {"title": "모바일 주소창 변화와 고정 헤더", "priority": "P2", "tags": ["@mobile", "@viewport", "@layout"]},
        {"title": "작은 화면 툴바 아이콘 밀도", "priority": "P2", "tags": ["@responsive", "@toolbar", "@ux"]},
        {"title": "차트와 시각화 요소의 소형 화면 가독성", "priority": "P3", "tags": ["@responsive", "@chart", "@data"]},
        {"title": "작은 화면 모달 최대 높이 계산", "priority": "P1", "tags": ["@responsive", "@modal", "@layout"]},
        {"title": "다단 폼의 한 컬럼 전환", "priority": "P1", "tags": ["@responsive", "@form", "@layout"]},
        {"title": "극단적으로 좁은 폭에서의 최소 사용성", "priority": "P3", "tags": ["@responsive", "@edgecase", "@layout"]},
        {"title": "울트라와이드 화면의 최대 폭 제약", "priority": "P3", "tags": ["@responsive", "@desktop", "@readability"]},
        {"title": "하단 탭 바와 다른 고정 요소 충돌", "priority": "P2", "tags": ["@mobile", "@tabbar", "@layout"]},
        {"title": "브레이크포인트 근처 레이아웃 흔들림", "priority": "P3", "tags": ["@responsive", "@stability", "@visual"]},
    ],
    "accessibility_and_i18n": [
        {"title": "시각적 역할과 DOM 의미 일치", "priority": "P1", "tags": ["@a11y", "@semantics", "@html"]},
        {"title": "필수 입력의 접근성 전달", "priority": "P2", "tags": ["@a11y", "@form", "@required"]},
        {"title": "토글 상태의 접근성 속성", "priority": "P2", "tags": ["@a11y", "@toggle", "@state"]},
        {"title": "입력 설명과 오류 메시지 연결", "priority": "P2", "tags": ["@a11y", "@validation", "@form"]},
        {"title": "반복 링크 텍스트의 문맥 구분", "priority": "P3", "tags": ["@a11y", "@link", "@content"]},
        {"title": "혼합 언어 문구의 lang 처리", "priority": "P3", "tags": ["@i18n", "@a11y", "@content"]},
        {"title": "자동 재생 콘텐츠의 제어 가능성", "priority": "P2", "tags": ["@a11y", "@motion", "@media"]},
        {"title": "모션 감소 선호 설정 반영", "priority": "P3", "tags": ["@a11y", "@motion", "@system-setting"]},
        {"title": "언어 전환 후 메타 정보 갱신", "priority": "P2", "tags": ["@i18n", "@seo", "@metadata"]},
        {"title": "숫자와 날짜의 자연스러운 낭독", "priority": "P3", "tags": ["@a11y", "@format", "@content"]},
        {"title": "색상 외 상태 구분 수단", "priority": "P3", "tags": ["@a11y", "@color", "@visual"]},
        {"title": "단축키 충돌과 안내", "priority": "P3", "tags": ["@a11y", "@keyboard", "@shortcut"]},
        {"title": "로딩 상태의 보조기기 전달", "priority": "P2", "tags": ["@a11y", "@loading", "@feedback"]},
        {"title": "IME 조합 입력 중 검증 간섭", "priority": "P2", "tags": ["@i18n", "@input", "@validation"]},
        {"title": "장식 요소의 접근성 트리 제외", "priority": "P3", "tags": ["@a11y", "@screenreader", "@content"]},
    ],
    "resilience_and_recovery": [
        {"title": "백엔드 재배포 중 일시 오류 복구", "priority": "P2", "tags": ["@deploy", "@recovery", "@network"]},
        {"title": "브라우저 종료 또는 크래시 직전 작업 보존", "priority": "P2", "tags": ["@crash", "@draft", "@recovery"]},
        {"title": "재시도 로직의 폭주 방지", "priority": "P3", "tags": ["@retry", "@performance", "@resilience"]},
        {"title": "캐시 데이터와 최신 데이터 충돌 안내", "priority": "P3", "tags": ["@cache", "@conflict", "@ux"]},
        {"title": "요청 취소 후 UI 정리", "priority": "P2", "tags": ["@abort", "@state", "@recovery"]},
        {"title": "부분 저장과 최종 제출 실패 구분", "priority": "P2", "tags": ["@draft", "@submit", "@feedback"]},
        {"title": "대기열 작업의 상태 재조회", "priority": "P3", "tags": ["@async-job", "@status", "@recovery"]},
        {"title": "동시 수정 충돌 감지", "priority": "P2", "tags": ["@conflict", "@multitab", "@data"]},
        {"title": "외부 의존 시스템 장애 안내", "priority": "P3", "tags": ["@dependency", "@error", "@content"]},
        {"title": "네트워크 복구 직후 자동 재전송 안전성", "priority": "P2", "tags": ["@offline", "@retry", "@duplicate"]},
        {"title": "백그라운드 전환 중 장시간 작업 추적", "priority": "P2", "tags": ["@background", "@progress", "@resilience"]},
        {"title": "실패 원인별 복구 문구 차별화", "priority": "P2", "tags": ["@error", "@feedback", "@recovery"]},
        {"title": "손상된 브라우저 저장소 초기화", "priority": "P3", "tags": ["@storage", "@startup", "@resilience"]},
        {"title": "진행률 표시와 실제 상태 일치", "priority": "P2", "tags": ["@progress", "@feedback", "@consistency"]},
        {"title": "장애 화면의 최소 탈출구 제공", "priority": "P1", "tags": ["@error", "@recovery", "@ux"]},
    ],
}


FOCUS_TEMPLATES = {
    "page_load_and_refresh": "{title} 상황에서 초기 렌더, 상태 복원, 재요청 처리와 화면 안정성이 흔들리지 않는지 확인한다.",
    "navigation_and_links": "{title} 흐름에서 링크 목적지, 히스토리, 현재 위치 표시와 이동 맥락이 일관적인지 확인한다.",
    "buttons_and_cta": "{title} 상황에서 버튼의 클릭 가능 상태, 시각 표현, 중복 실행 방지와 후속 상태 전환이 자연스러운지 본다.",
    "forms_and_inputs": "{title} 과정에서 입력값 반영, 포커스 이동, 필드 상태와 주변 레이아웃이 깨지지 않는지 확인한다.",
    "validation_and_feedback": "{title} 과정에서 검증 기준, 오류 노출, 성공/실패 피드백과 복구 동선이 사용자에게 명확한지 본다.",
    "search_filter_and_sort": "{title} 흐름에서 검색 조건, 필터 상태, 정렬 결과와 화면 맥락 유지가 정확한지 확인한다.",
    "content_lists_and_tables": "{title} 상황에서 목록 구조, 항목 정렬, 선택 상태, 빈 상태와 보조 액션 연결이 정확한지 본다.",
    "overlays_and_interactions": "{title} 과정에서 레이어 상태, 포커스, 배경 스크롤, 닫힘 정책과 위치 계산이 안정적인지 확인한다.",
    "auth_and_session": "{title} 흐름에서 인증 상태, 세션 처리, 권한 분기와 안내 문구가 정책과 일치하는지 본다.",
    "responsive_and_layout": "{title} 상황에서 브레이크포인트 전환, 고정 요소, 텍스트 줄바꿈과 클릭 영역이 무너지지 않는지 확인한다.",
    "accessibility_and_i18n": "{title} 상황에서 의미 구조, 키보드 접근, 낭독 품질, 언어/포맷 일관성이 확보되는지 본다.",
    "resilience_and_recovery": "{title} 상황에서 오류 감지, 재시도, 상태 복구, 데이터 보존과 사용자 탈출 경로가 충분한지 확인한다.",
}


EXPECTED_TEMPLATES = {
    "page_load_and_refresh": "흰 화면, 무한 로딩, 중복 요청, 레이아웃 붕괴 없이 화면이 다시 안정적인 usable 상태로 돌아온다.",
    "navigation_and_links": "이동 결과는 사용자의 기대와 대체로 일치하고, 잘못된 경로·루프·맥락 손실이 없다.",
    "buttons_and_cta": "버튼 상태와 실제 동작이 일치하며, 오동작이나 중복 처리 없이 의도한 결과만 발생한다.",
    "forms_and_inputs": "입력과 선택 결과가 정확히 반영되고, 필드 주변 UI나 제출 흐름이 비정상 상태에 빠지지 않는다.",
    "validation_and_feedback": "사용자는 왜 실패했는지 또는 왜 성공했는지 즉시 이해할 수 있고, 다음 행동으로 자연스럽게 이어진다.",
    "search_filter_and_sort": "조건과 결과가 서로 맞물려 동작하며, 상태 손실·잘못된 결과·혼란스러운 복귀 동선이 없다.",
    "content_lists_and_tables": "데이터가 많거나 적어도 구조가 유지되고, 각 항목과 보조 액션은 정확한 대상에 연결된다.",
    "overlays_and_interactions": "오버레이는 필요한 순간에만 열리고 닫히며, 포커스와 스크롤·위치 계산도 안정적으로 유지된다.",
    "auth_and_session": "인증과 세션 처리는 안전하고 예측 가능하며, 권한과 상태 변화가 UI 전반에 일관되게 반영된다.",
    "responsive_and_layout": "작은 화면과 큰 화면 모두에서 텍스트·버튼·고정 요소가 겹치지 않고 핵심 UX가 유지된다.",
    "accessibility_and_i18n": "보조기기 사용자와 다국어 사용자 모두 핵심 정보와 기능을 무리 없이 이해하고 사용할 수 있다.",
    "resilience_and_recovery": "실패는 설명 가능하게 노출되고, 재시도나 복구 이후에도 데이터와 상태가 안전하게 정리된다.",
}


def suffix_num(scenario_id: str) -> int:
    return int(scenario_id.split("-")[-1])


def main() -> None:
    obj = json.loads(TARGET.read_text(encoding="utf-8"))
    existing_ids = {s["scenarioId"] for s in obj["scenarios"]}
    generated_map: dict[str, dict[str, object]] = {}

    additions: list[dict[str, object]] = []
    for category in CATEGORY_ORDER:
        prefix = PREFIX[category]
        for offset, item in enumerate(TOPICS[category], start=11):
            scenario_id = f"GENERAL-{prefix}-{offset:03d}"
            generated = {
                "scenarioId": scenario_id,
                "category": category,
                "title": str(item["title"]),
                "priority": item["priority"],
                "focus": FOCUS_TEMPLATES[category].format(title=item["title"]),
                "expected": EXPECTED_TEMPLATES[category],
                "tags": item["tags"],
            }
            generated_map[scenario_id] = generated
            if scenario_id not in existing_ids:
                additions.append(generated)
                existing_ids.add(scenario_id)

    normalized: list[dict[str, object]] = []
    for scenario in obj["scenarios"]:
        scenario_id = scenario["scenarioId"]
        if scenario_id in generated_map:
            normalized.append(generated_map[scenario_id])
        else:
            normalized.append(scenario)
    obj["scenarios"] = normalized

    if additions:
        obj["scenarios"].extend(
            generated_map[item["scenarioId"]] for item in additions
        )
    order_map = {name: idx for idx, name in enumerate(CATEGORY_ORDER)}
    obj["scenarios"].sort(key=lambda s: (order_map[s["category"]], suffix_num(s["scenarioId"])))
    obj["scenarioCount"] = len(obj["scenarios"])
    obj["description"] = (
        "페이지 로드, 네비게이션, 버튼, 폼, 검증, 검색, 리스트, "
        "오버레이, 인증, 반응형, 접근성, 복구/회복탄력성까지 폭넓게 다루는 "
        f"범용 QA 시나리오 {obj['scenarioCount']}개 목록."
    )
    for category in obj["categories"]:
        category["count"] = sum(1 for s in obj["scenarios"] if s["category"] == category["id"])

    TARGET.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(
        {
            "added": len(additions),
            "scenarioCount": obj["scenarioCount"],
            "categoryCounts": {c["id"]: c["count"] for c in obj["categories"]},
        },
        ensure_ascii=False,
        indent=2,
    ))


if __name__ == "__main__":
    main()
