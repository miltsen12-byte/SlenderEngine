@echo off
setlocal
cd /d "%~dp0" || exit /b 1
title Qwen4 35B MACaQ-R - 64K RAM KV - CPU Vision
for %%F in ("python\python.exe" "launch.py" "engine-poly\strata-poly.exe" "vision64.py" "qwen4-vision\strata-vision.exe" "qwen4-vision\mmproj-BF16.gguf") do (
  if not exist "%%~F" (
    echo Missing %%~F. Extract the add-on into your existing PolyStrata Qwen4 folder beside launch.py.
    if /i not "%~1"=="--check" pause
    exit /b 1
  )
)
"python\python.exe" -B -X utf8 -u vision64.py %*
set "rc=%errorlevel%"
if not "%rc%"=="0" if /i not "%~1"=="--check" pause
exit /b %rc%
