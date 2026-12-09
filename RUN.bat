
@echo off
cd /d "%~dp0"

echo Starting VoiceForgeAI...

if not exist "venv\Scripts\python.exe" (
    echo ERROR: venv Python not found.
    pause
    exit /b 1
)

"venv\Scripts\python.exe" -m pip install -r requirements.txt

"venv\Scripts\python.exe" -m py_compile main.py
if errorlevel 1 (
    echo ERROR: Python syntax check failed.
    pause
    exit /b 1
)

"venv\Scripts\python.exe" main.py

pause
