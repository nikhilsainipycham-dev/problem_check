@echo off
setlocal
cd /d "%~dp0"
echo ==========================================
echo VoiceForgeAI - Windows setup
echo ==========================================
where py >nul 2>nul
if errorlevel 1 (
  echo Python Launcher not found. Install Python 3.11 from python.org and enable Add Python to PATH.
  pause
  exit /b 1
)
if not exist ".venv\Scripts\python.exe" (
  echo Creating Python 3.11 virtual environment...
  py -3.11 -m venv .venv
  if errorlevel 1 (
    echo Could not create Python 3.11 environment. Confirm Python 3.11 is installed: py -0p
    pause
    exit /b 1
  )
)
echo Upgrading pip...
".venv\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 goto failed
echo Installing VoiceForgeAI dependencies...
".venv\Scripts\python.exe" -m pip install --prefer-binary -r requirements.txt
if errorlevel 1 goto failed
echo.
echo Setup complete. Next run INSTALL_HINDI_TRANSLATION.bat, then RUN.bat.
pause
exit /b 0
:failed
echo.
echo SETUP FAILED. Copy the error shown above and send it to ChatGPT.
pause
exit /b 1
