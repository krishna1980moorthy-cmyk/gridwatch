@echo off
setlocal
title GRIDWATCH Launcher

set "ROOT=D:\GridWatch"
if not exist "%ROOT%" (
    echo [ERROR] GRIDWATCH root not found at %ROOT%
    exit /b 1
)

echo ==================================================
echo   GRIDWATCH - Predictive Maintenance Dashboard
echo ==================================================
echo [1/2] Starting FastAPI backend on http://127.0.0.1:8000 ...
start "GRIDWATCH Backend" cmd /k "cd /d %ROOT% && python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload"

if exist "%ROOT%\frontend\package.json" (
    echo [2/2] Starting Vite frontend on http://127.0.0.1:5173 ...
    start "GRIDWATCH Frontend" cmd /k "cd /d %ROOT%\frontend && npm run dev -- --host 127.0.0.1 --port 5173"
) else (
    echo [WARN] frontend\package.json not found. Skipping frontend launch.
)

echo.
echo API Docs : http://127.0.0.1:8000/docs
echo Frontend : http://127.0.0.1:5173
echo Close the spawned terminal windows to stop GRIDWATCH.
endlocal
