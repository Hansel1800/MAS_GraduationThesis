@echo off
chcp 65001 >nul
title BAV Global Multi-Agent Manager
echo Bat dau khoi chay BAV Global Multi-Agent Services...
echo ==========================================================

rem Lay duong dan goc
set "BASE_DIR=%~dp0"
if "%BASE_DIR:~-1%"=="\" set "BASE_DIR=%BASE_DIR:~0,-1%"

set "PYTHONPATH=%BASE_DIR%"

rem ── Clear cache truoc khi chay ──────────────────────────────
echo [0/4] Xoa cache cu...

rem Clear Python __pycache__
for /d /r "%BASE_DIR%\server" %%d in (__pycache__) do (
    if exist "%%d" rd /s /q "%%d" 2>nul
)

rem Clear Python .pyc files
del /s /q "%BASE_DIR%\server\*.pyc" 2>nul

rem Clear React build cache
if exist "%BASE_DIR%\client\alothanh\.cache" rd /s /q "%BASE_DIR%\client\alothanh\.cache" 2>nul
if exist "%BASE_DIR%\client\alothanh\node_modules\.cache" rd /s /q "%BASE_DIR%\client\alothanh\node_modules\.cache" 2>nul

echo    Cache da duoc xoa thanh cong!
echo.

echo [1/4] Khoi dong Backend Server (FastAPI)...
start "BAV Server (FastAPI)" cmd /k "cd /d "%BASE_DIR%" && "%BASE_DIR%\.venv\Scripts\python.exe" server\main.py"

echo [2/4] Khoi dong Frontend (React)...
start "BAV Frontend (React)" cmd /k "cd /d "%BASE_DIR%\client\alothanh" && set BROWSER=none && npm start"

echo [3/4] Khoi dong Streamlit Dashboard...
start "BAV Dashboard" cmd /k "cd /d "%BASE_DIR%" && "%BASE_DIR%\.venv\Scripts\streamlit.exe" run dashboard\monitor.py"

echo [4/4] Khoi dong Ngrok (Port 8000)...
start "Ngrok Port 8000" cmd /k "ngrok http 8000"

echo ==========================================================
echo BAV SYSTEM STARTED SUCCESSFULLY!
echo Tat ca cac service da duoc mo trong cac cua so Terminal rieng biet.
echo.
echo Chi tiet cac cong dang chay:
echo   - Backend API:    http://localhost:8000
echo   - Giao dien (FE): Cong mac dinh React (thuong la 3000)
echo   - Dashboard:      http://localhost:8501
echo   - Ngrok:          Dang forward port 8000
echo.
echo Ghi chu: De tat server, ban chi can dong cac cua so Terminal vua duoc mo len.
echo ==========================================================
pause
