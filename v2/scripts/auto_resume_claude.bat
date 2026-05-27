@echo off
REM v2 teacher 데이터 생성 자동 재개 스크립트
REM Windows 작업 스케줄러로 호출됨 — 토큰 갱신 후 자동 실행

set PROJECT_DIR=C:\Users\SSAFY\Documents\A101 테스트\vertex_Gemma4
cd /d "%PROJECT_DIR%"

REM 로그 파일 (timestamp 별)
set LOG=%PROJECT_DIR%\v2\data\teacher_outputs\claude\_auto_run_%date:~0,4%%date:~5,2%%date:~8,2%_%time:~0,2%%time:~3,2%.log
set LOG=%LOG: =0%

echo ============================================ >> "%LOG%"
echo Auto-resume started: %date% %time%           >> "%LOG%"
echo ============================================ >> "%LOG%"

REM Claude Code 비대화형 호출 - 수작업 (manual) 처리만 사용
claude -p "v2 데이터 생성을 이어서 진행해줘. 반드시 수작업으로만 처리 — v2/scripts/v2_gen_apple.py 나 v2/scripts/v2_gen_generic.py 같은 자동 generator 스크립트 사용 금지.^
^
다음 절차로:^
1. python v2/scripts/v2_teacher_runner.py resume --teacher claude 실행해서 현재 진행 상태와 다음 input 확인^
2. v2/docs/claude_데이터생성가이드.md 의 처리 흐름을 따라 pending inputs 를 가능한 만큼 수작업 처리^
3. 각 input 마다 직접 분석 → 시나리오 suite JSON 을 직접 작성하여 v2/.tmp_claude_out.json 에 저장 → save 커맨드로 검증/저장^
4. 시나리오 품질 기준: input 당 25~40 시나리오, 페르소나/mix/priority 충실히 반영, waitFor + capture+stored archetype 적극 활용, reasoning 200~600자, 사이트 특화 archetype 발굴^
5. 토큰 한도 도달 직전이면 안전하게 마지막 input 의 save 까지만 끝내고 종료^
6. 종료 직전 python v2/scripts/v2_teacher_runner.py note --teacher claude -m '자동 수작업 실행 N건 처리 완료' 로 메모 추가" >> "%LOG%" 2>&1

echo Starting Codex companion resume: %date% %time% >> "%LOG%"
call "%~dp0auto_resume_codex.bat" >> "%LOG%" 2>&1
echo Codex companion resume finished: %date% %time% >> "%LOG%"

echo Auto-resume finished: %date% %time% >> "%LOG%"
echo. >> "%LOG%"
