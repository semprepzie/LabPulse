@echo off
cd /d "%~dp0"
if not exist frontend\dist\index.html call setup_faculty.bat
cd /d "%~dp0"
echo Use only on an isolated trusted network. Faculty access uses HTTP.
.venv\Scripts\python.exe server.py --open --lan
pause
