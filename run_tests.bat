@echo off
cd /d "%~dp0"
.venv\Scripts\python.exe -m pytest -q || exit /b 1
cd frontend
call npm run build
