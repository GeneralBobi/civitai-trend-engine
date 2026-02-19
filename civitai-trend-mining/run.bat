@echo off
title Civitai Trend Miner

echo.
echo  ================================================
echo   CIVITAI TREND MINER BY LOONALONE
echo  ================================================
echo.

:: ── Python path — update this if your version is different ────
set PYTHON=%LOCALAPPDATA%\Programs\Python\Python312\python.exe
set PIP=%LOCALAPPDATA%\Programs\Python\Python312\Scripts\pip.exe

:: ── Verify Python exists at that path ─────────────────────────
if not exist "%PYTHON%" (
    echo [ERROR] Python not found at:
    echo         %PYTHON%
    echo.
    echo  Open run.bat and update the PYTHON= line to your actual path.
    echo  Hint: run  where.exe python  or check %LOCALAPPDATA%\Programs\Python\
    pause
    exit /b 1
)

:: ── Move to project root ───────────────────────────────────────
cd /d "%~dp0"

:: ── Install dependencies ───────────────────────────────────────
echo [1/3] Checking dependencies...
"%PIP%" install -r requirements.txt --quiet

:: ── Create data folder if needed ──────────────────────────────
if not exist "data\collections" mkdir "data\collections"

:: ── Start FastAPI backend ──────────────────────────────────────
echo [2/3] Starting backend...
start "Civitai Backend" /min cmd /c "cd /d C:\Projects\civitai-trend-mining\backend && "%PYTHON%" -m uvicorn main:app --host 127.0.0.1 --port 8001 --reload"

:: ── Wait for backend to be ready ──────────────────────────────
echo [3/3] Waiting for server...
timeout /t 3 /nobreak >nul

:: ── Open browser ──────────────────────────────────────────────
echo Opening UI...
start http://localhost:8001

echo.
echo  Server running at http://localhost:8001
echo  Close this window or the backend window to stop.
echo.
pause