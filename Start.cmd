@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    py -3.12 -m venv .venv
    if errorlevel 1 goto failed
)
".venv\Scripts\python.exe" -B bootstrap.py
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -B -X utf8 run.py
if not errorlevel 1 exit /b 0
:failed
echo Please check Python 3.12, your network and the error above.
pause
exit /b 1
