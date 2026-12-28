@echo off
setlocal
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe call setup_student.bat
if not exist frontend\dist\student.html call setup_student.bat
cd /d "%~dp0"
echo LabPulse sends system metrics and exercise reports. Ctrl+C stops the agent.
choice /M "Allow faculty-approved packages in the isolated LabPulse environment"
if errorlevel 2 (
  .venv\Scripts\python.exe -m agent.main
) else (
  .venv\Scripts\python.exe -m agent.main --allow-install
)
pause
