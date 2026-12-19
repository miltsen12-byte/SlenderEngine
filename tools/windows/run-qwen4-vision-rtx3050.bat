@echo off
setlocal EnableExtensions EnableDelayedExpansion

rem SlenderEngine Qwen4-35B-A3B Vision launcher for Windows / RTX 3050 4 GB.
rem Usage:
rem   run-qwen4-vision.bat
rem   run-qwen4-vision.bat "D:\Models\your-qwen4-model-00001-of-00002.gguf" "D:\Models\mmproj-F16.gguf"

set "ROOT=%~dp0"
set "MODEL_DIR=D:\Models"
set "PORT=8081"
set "CONTEXT=65536"
set "MODEL=%~1"
set "MMPROJ=%~2"

echo.
echo ============================================================
echo  SlenderEngine - Qwen4-35B-A3B Vision (RTX 3050 / 4 GB)
echo ============================================================
echo.

if not exist "%MODEL_DIR%\" (
    echo ERROR: Model directory not found: %MODEL_DIR%
    echo Create D:\Models and place the Qwen4 GGUF and mmproj GGUF there.
    pause
    exit /b 1
)

if not defined MODEL (
    for /r "%MODEL_DIR%" %%F in (*Qwen4*35B*A3B*00001-of-00002.gguf) do if not defined MODEL set "MODEL=%%~fF"
)
if not defined MODEL (
    for /r "%MODEL_DIR%" %%F in (*Qwen4*35B*A3B*.gguf) do if not defined MODEL set "MODEL=%%~fF"
)
if not defined MODEL (
    echo ERROR: Could not automatically find a Qwen4-35B-A3B model GGUF.
    echo Run this BAT with the model's first GGUF shard as argument 1:
    echo   run-qwen4-vision.bat "D:\Models\your-model-00001-of-00002.gguf"
    pause
    exit /b 2
)
if not exist "%MODEL%" (
    echo ERROR: Model file does not exist: %MODEL%
    pause
    exit /b 2
)

if not defined MMPROJ (
    for /r "%MODEL_DIR%" %%F in (mmproj-F16*.gguf) do if not defined MMPROJ set "MMPROJ=%%~fF"
)
if not defined MMPROJ (
    for /r "%MODEL_DIR%" %%F in (mmproj-BF16*.gguf) do if not defined MMPROJ set "MMPROJ=%%~fF"
)
if not defined MMPROJ (
    for /r "%MODEL_DIR%" %%F in (*mmproj*.gguf) do if not defined MMPROJ set "MMPROJ=%%~fF"
)
if not defined MMPROJ (
    echo ERROR: No mmproj GGUF found under %MODEL_DIR%.
    echo Download the Qwen4-compatible Qwen3-VL mmproj GGUF and put it in D:\Models.
    echo The launcher prefers mmproj-F16, then mmproj-BF16, then another *mmproj*.gguf.
    pause
    exit /b 3
)
if not exist "%MMPROJ%" (
    echo ERROR: MMProj file does not exist: %MMPROJ%
    pause
    exit /b 3
)

if not exist "%ROOT%slenderengine.exe" (
    echo ERROR: slenderengine.exe is missing beside this launcher.
    echo Extract the complete SlenderEngine-Windows-RTX3050-Vision artifact.
    pause
    exit /b 4
)
if not exist "%ROOT%server\__main__.py" (
    echo ERROR: The server folder is missing from this build package.
    pause
    exit /b 4
)
if not exist "%ROOT%web\index.html" (
    echo ERROR: The Web UI folder is missing from this build package.
    pause
    exit /b 4
)

echo Model : %MODEL%
echo MMProj: %MMPROJ%
echo Context: %CONTEXT% tokens
echo KV: int8, 4,096-token GPU-resident window; remaining KV is host-RAM backed in low-VRAM mode.
echo.

where py >nul 2>nul
if errorlevel 1 goto USE_PYTHON
set "PY_CMD=py -3"
goto PYTHON_SELECTED

:USE_PYTHON
where python >nul 2>nul
if errorlevel 1 goto NO_PYTHON
set "PY_CMD=python"

:PYTHON_SELECTED
if not exist "%ROOT%.venv\Scripts\python.exe" (
    echo A private Python environment is needed for the Web UI and image-upload API.
    echo Python 3.10 or newer is required.
    set /p "INSTALL=Create .venv and install the server dependencies now? [Y/N]: "
    if /i not "!INSTALL!"=="Y" goto CANCELLED
    %PY_CMD% -m venv "%ROOT%.venv"
    if errorlevel 1 goto VENV_FAILED
    "%ROOT%.venv\Scripts\python.exe" -m pip install -r "%ROOT%requirements-server.txt"
    if errorlevel 1 goto DEPS_FAILED
)

set "PYTHON=%ROOT%.venv\Scripts\python.exe"
"%PYTHON%" -c "import starlette, uvicorn, httpx, PIL, psutil" >nul 2>nul
if errorlevel 1 (
    echo The private Python environment is missing one or more server packages.
    set /p "INSTALL=Install or repair the server dependencies now? [Y/N]: "
    if /i not "%INSTALL%"=="Y" goto CANCELLED
    "%PYTHON%" -m pip install -r "%ROOT%requirements-server.txt"
    if errorlevel 1 goto DEPS_FAILED
)

cd /d "%ROOT%"
echo Starting the vision-enabled Web UI and API...
echo Open http://127.0.0.1:%PORT% after the model reports READY.
echo Press Ctrl+C in this window to stop the server.
echo.

"%PYTHON%" -m server --host 127.0.0.1 --port %PORT% --bin-dir "%ROOT%" --web-dir "%ROOT%web" --model-dir "%MODEL_DIR%" --model "%MODEL%" --mmproj "%MMPROJ%" --max-context %CONTEXT% --kv int8 --kv-resident 4096
exit /b %ERRORLEVEL%

:NO_PYTHON
echo ERROR: Python 3.10 or newer was not found.
echo Install Python from python.org, then run this launcher again.
pause
exit /b 5

:VENV_FAILED
echo ERROR: Could not create the private Python environment.
pause
exit /b 6

:DEPS_FAILED
echo ERROR: Could not install the server dependencies.
echo Check your internet connection and the Python installation, then rerun.
pause
exit /b 7

:CANCELLED
echo Launch cancelled. No model or MMProj files were changed.
pause
exit /b 8
