@echo off
title MZT Voice Controller - Windows 11 Auto Setup
echo =======================================================
echo     MZT VOICE CONTROLLER - WINDOWS 11 1-CLICK RUNNER
echo =======================================================
echo.

:: Show starting diagnostics so the window never closes instantly
echo [DIAGNOSTIC] Checking your system environment...

:: Check if Python is installed
set PYTHON_CMD=none

python --version >nul 2>&1
if %errorlevel% equ 0 (
    set PYTHON_CMD=python
    goto python_found
)

py --version >nul 2>&1
if %errorlevel% equ 0 (
    set PYTHON_CMD=py
    goto python_found
)

:python_found
if "%PYTHON_CMD%"=="none" (
    echo.
    echo =======================================================
    echo ❌ ERROR: Python is not installed or not in your System PATH!
    echo =======================================================
    echo.
    echo To fix this and run your Voice Controller:
    echo 1. Open the Microsoft Store on your PC.
    echo 2. Search for "Python 3.11" or "Python 3.12" and click Install.
    echo.
    echo OR:
    echo 1. Download it from: https://www.python.org/downloads/
    echo 2. IMPORTANT: During installation, check the box that says:
    echo    "Add Python.exe to PATH" at the bottom of the installer window!
    echo.
    echo After installing Python, close this window and double-click "run.bat" again.
    echo =======================================================
    echo.
    pause
    exit /b
)

echo [INFO] Python detected successfully! Using command: %PYTHON_CMD%
%PYTHON_CMD% --version
echo.

:: Check if virtual environment exists, if not create it
if not exist "venv" (
    echo [INFO] Creating safe, isolated Virtual Environment (venv)...
    %PYTHON_CMD% -m venv venv
    if %errorlevel% neq 0 (
        echo ❌ ERROR: Could not create Python virtual environment.
        echo Please ensure you have administrator or folder write permissions.
        pause
        exit /b
    )
)

:: Activate Virtual Environment
echo [INFO] Activating virtual environment...
if exist "venv\Scripts\activate.bat" (
    call venv\Scripts\activate.bat
) else (
    echo ❌ ERROR: Virtual environment setup is incomplete. Deleting broken venv...
    rmdir /s /q venv
    echo Please run "run.bat" again to recreate the environment.
    pause
    exit /b
)

:: Install requirements
echo [INFO] Checking and auto-installing required library packages...
python -m pip install --upgrade pip
pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo.
    echo ⚠️ WARNING: Some packages failed to install.
    echo The app will attempt to launch anyway...
    echo.
)

:: Launch the main application
echo.
echo [SUCCESS] Starting MZT Voice Controller App...
echo =======================================================
python main.py
if %errorlevel% neq 0 (
    echo.
    echo ❌ ERROR: Application closed unexpectedly or failed to launch.
    echo Please read any error messages displayed above.
    echo.
    pause
)
