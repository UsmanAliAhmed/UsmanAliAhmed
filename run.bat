@echo off
title Infinix Hot 40i Voice Controller - Auto Setup
echo =======================================================
echo     INFINIX HOT 40I VOICE CONTROLLER - 1-CLICK RUNNER
echo =======================================================
echo.

:: Check if Python is installed
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python is not installed or not in System PATH!
    echo Please install Python 3.8+ from https://www.python.org/
    echo Make sure to check the box: "Add Python to PATH" during installation.
    echo.
    pause
    exit /b
)

:: Check if virtual environment exists, if not create it
if not exist "venv" (
    echo [INFO] Creating Python Virtual Environment (venv)...
    python -m venv venv
)

:: Activate Virtual Environment & Install requirements
echo [INFO] Activating virtual environment...
call venv\Scripts\activate

echo [INFO] Checking / Installing dependencies from requirements.txt...
pip install -r requirements.txt

:: Launch the main application
echo.
echo [SUCCESS] Starting Infinix Hot 40i Voice Controller App...
echo =======================================================
python main.py

pause
