@echo off
setlocal
cd /d "%~dp0"
if not exist frontend\dist\index.html (
    call setup_faculty.bat
    if errorlevel 1 goto failed
)
if not exist .venv\Scripts\python.exe (
    python -m venv .venv || goto failed
)
.venv\Scripts\python.exe -c "import fastapi, bcrypt, cryptography, uvicorn, sqlalchemy, websockets" 2>nul
if errorlevel 1 (
    .venv\Scripts\python.exe -m pip install -r backend\requirements.txt || goto failed
)
echo Faculty access stays on this PC. Use Device Registration to share the LAN profile.
.venv\Scripts\python.exe server.py --open --demo
if errorlevel 1 goto failed
pause
exit /b 0
:failed
echo Check the error above. Install Python 3.12 with PATH enabled and connect to the internet for first setup.
pause
exit /b 1
