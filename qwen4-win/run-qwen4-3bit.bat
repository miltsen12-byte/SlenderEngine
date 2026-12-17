@echo off
setlocal
cd /d "%~dp0" || exit /b 1
title PolyStrata - Qwen4 35B MACaQ-R - RTX 3050
if not exist "python\python.exe" (
    echo Extract the entire ZIP to a writable folder before running this launcher.
    pause
    exit /b 1
)
"python\python.exe" -B -X utf8 -u launch.py %*
set "rc=%errorlevel%"
if not "%rc%"=="0" if /i not "%~1"=="--check" pause
exit /b %rc%
