@echo off
setlocal
cd /d "%~dp0"
python -m venv .venv || exit /b 1
.venv\Scripts\python.exe -m pip install -r backend\requirements.txt -r agent\requirements.txt || exit /b 1
cd frontend
call npm ci || exit /b 1
call npm run build || exit /b 1
echo Ready. Run start_simulation.bat or start_faculty.bat.
