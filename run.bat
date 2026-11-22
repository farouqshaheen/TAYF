@echo off
REM ============================================================
REM  TAYF - one-click launcher for Windows
REM  Double-click this file (or run "run.bat" in a terminal).
REM  Installs missing requirements once, then starts the app.
REM ============================================================
chcp 65001 >nul
cd /d "%~dp0"

REM Prefer the "py" launcher, fall back to "python".
set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY (
    where python >nul 2>nul && set "PY=python"
)
if not defined PY (
    echo [TAYF] Python is not installed. Install it from https://www.python.org/downloads/
    echo        and tick "Add python.exe to PATH" during setup.
    pause
    exit /b 1
)

%PY% -c "import streamlit, plotly, numpy, pandas, scipy" >nul 2>nul
if errorlevel 1 (
    echo [TAYF] Installing requirements - first run only...
    %PY% -m pip install -r requirements.txt
    if errorlevel 1 (
        echo [TAYF] Installing requirements failed. Check your internet connection.
        pause
        exit /b 1
    )
)

echo [TAYF] Starting... the browser opens at http://localhost:8501
echo [TAYF] Close this window or press Ctrl+C to stop.
%PY% -m streamlit run app.py %*
pause
