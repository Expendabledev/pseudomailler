@echo off
title Pseudo Mailer
color 0B
cd /d "%~dp0"
echo.
echo  ============================================
echo   PSEUDO MAILER - Universal Email Sender
echo  ============================================
echo.
IF NOT EXIST "%~dp0pseudomailer.py" (
    echo  [ERROR] pseudomailer.py not found in this folder!
    pause & exit /b 1
)
python --version >nul 2>&1
IF ERRORLEVEL 1 (
    echo  [ERROR] Python not found!
    echo  Install from: https://www.python.org/downloads/
    echo  Check "Add Python to PATH" during install.
    pause & exit /b 1
)
echo  [OK] Python found.
echo  [..] Installing dependencies...
python -m pip install rich sendgrid --quiet 2>nul
echo  [OK] Ready.
echo.
python "%~dp0pseudomailer.py"
echo.
echo  ============================================
echo   Session ended. Press any key to close.
echo  ============================================
pause >nul
