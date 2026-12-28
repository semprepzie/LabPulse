@echo off
setlocal
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe call setup_student.bat
cd /d "%~dp0"
echo LabPulse sends computer health and tool versions. Close the panel to disconnect.
.venv\Scripts\python.exe -m agent.main --panel
if errorlevel 1 pause
