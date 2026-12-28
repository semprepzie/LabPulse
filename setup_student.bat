@echo off
setlocal
cd /d "%~dp0"
python -m venv .venv || exit /b 1
.venv\Scripts\python.exe -m pip install -r agent\requirements.txt || exit /b 1
if exist frontend\dist\student.html exit /b 0
cd frontend
call npm ci || exit /b 1
call npm run build || exit /b 1
echo Ready. Run start_student.bat.
