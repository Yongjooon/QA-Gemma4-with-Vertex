# QA 실행 계약 (압축본)

다음 화이트리스트만 사용. 외부 값은 validator가 거부.

## 12 step types
goto, fill, click, expect, capture, scroll, scrollToElement, waitFor, select, check, uncheck, press

## 13 matchers (assertion.matcher)
toHaveURL, toContainURL, toBeVisible, toBeHidden, toHaveText, toContainText, toHaveValue, toHaveAttribute, toHaveCountGreaterThan, toChangeFromStored, textOrAriaStateChanged, toHaveScrollYLessThanOrEqual, toSatisfyAny

## 10 capture kinds (capture.kind)
text, innerText, textContent, value, attribute, aria, screenshot, visible, url, scrollY
(`attribute` kind requires `attributeName`)

## 7 expectedSignal types (expectedSignals[].type)
urlChanged, urlChangedOptional, networkRequest, domChanged, domChangedOptional, scrollChanged, elementVisible

## Locator resolution
targetRef.nodeId 우선 → 못 찾으면 resolution.locatorFallback {strategy, value} 사용.
strategy: testId | role | label | placeholder | text | css | xpath

## Variable namespaces (scenario.data 입력값만 immutable)
${data.X} (입력) | ${captured.X} (capture로 저장) | ${credential.X} (보안)

## Required suite-level fields
suiteId, title, description, analysisContext{analysisJobId, finalUrl, pageTitle}, environment{baseURL, locale, timezoneId, viewport}, defaults{executionPolicy, reporting, safety}, scenarios[]

## Required scenario fields
scenarioId, title, priority (P0|P1|P2|P3), tags[], preconditions[], steps[]

## Required step fields (per type)
- goto: type, url
- click/fill/check/uncheck/scrollToElement: type, targetRef, resolution
- fill: + input{valueTemplate}
- select: + input{value}
- press: + key
- expect: + assertion{matcher, ...}
- capture: + targetRef, resolution, capture{kind, saveAs}
- scroll: + scroll{direction(up|down|left|right), by}
- waitFor: + targetRef, resolution, waitFor{kind}

## Safety flags (defaults.safety)
allowExternalNavigation, allowFileUpload, allowDestructiveAction, allowSensitiveAuthAction
(default all false; outbound external navigation→ true 필요시만)

## Output rule
JSON 단일 객체. 마크다운 코드 펜스 / 설명 텍스트 / _comment / _covers 금지.
`scenario.data` 안의 ${var} 참조는 반드시 동일 시나리오 data 또는 이전 capture에 존재.
