@echo off
chcp 65001 >nul
set PROJECT_DIR=C:\Users\SSAFY\Documents\A101 테스트\vertex_Gemma4
cd /d "%PROJECT_DIR%"
set LOG=%PROJECT_DIR%\v2\data\teacher_outputs\claude\_scheduler_test.log

set CLAUDE_BIN=
for /d %%D in ("%USERPROFILE%\.vscode\extensions\anthropic.claude-code-*-win32-x64") do set CLAUDE_DIR=%%D
if defined CLAUDE_DIR set CLAUDE_BIN=%CLAUDE_DIR%\resources\native-binary\claude.exe

echo ============================================ >> "%LOG%"
echo Scheduler test started at %date% %time%      >> "%LOG%"
echo CLAUDE_BIN=%CLAUDE_BIN%                      >> "%LOG%"

if not defined CLAUDE_BIN (
    echo ERROR: claude binary not found in vscode extensions >> "%LOG%"
    goto :end
)
if not exist "%CLAUDE_BIN%" (
    echo ERROR: claude binary path missing: %CLAUDE_BIN% >> "%LOG%"
    goto :end
)

"%CLAUDE_BIN%" -p "scheduler test. just answer 'scheduler-ok' and write current time to _scheduler_test_ok.txt. nothing else." >> "%LOG%" 2>&1

:end
echo Scheduler test finished at %date% %time%     >> "%LOG%"
echo. >> "%LOG%"
