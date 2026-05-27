@echo off
setlocal

set SCRIPT_DIR=%~dp0
pushd "%SCRIPT_DIR%..\.." || exit /b 1

if not exist "v2\data\teacher_outputs\codex\_resume_logs" mkdir "v2\data\teacher_outputs\codex\_resume_logs"

for /f %%I in ('powershell.exe -NoProfile -Command "Get-Date -Format yyyyMMdd_HHmmss"') do set STAMP=%%I
set LOG=%CD%\v2\data\teacher_outputs\codex\_resume_logs\codex_bat_%STAMP%.log

echo ============================================ >> "%LOG%"
echo Codex auto-resume started: %date% %time%     >> "%LOG%"
echo ============================================ >> "%LOG%"

powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%SCRIPT_DIR%codex_resume_manual_teacher.ps1" >> "%LOG%" 2>&1
set EXITCODE=%ERRORLEVEL%

echo Codex auto-resume finished: %date% %time% exitCode=%EXITCODE% >> "%LOG%"
echo. >> "%LOG%"

popd
exit /b %EXITCODE%
