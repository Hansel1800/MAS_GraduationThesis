@echo off
set "BASE_DIR=D:\Graduation_Thesis"
start "BAV Server (FastAPI)" cmd /k "cd /d "%BASE_DIR%" && "%BASE_DIR%\.venv\Scripts\python.exe" server\main.py"
