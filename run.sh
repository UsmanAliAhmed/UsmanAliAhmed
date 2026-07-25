#!/bin/bash

echo "======================================================="
echo "    INFINIX HOT 40I VOICE CONTROLLER - 1-CLICK RUNNER"
echo "======================================================="
echo ""

# Check if Python is installed
if ! command -v python3 &> /dev/null
then
    echo "[ERROR] Python 3 is not installed!"
    echo "Please install Python 3.8+ for your Operating System."
    exit 1
fi

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo "[INFO] Creating Python Virtual Environment (venv)..."
    python3 -m venv venv
fi

# Activate virtual environment
echo "[INFO] Activating virtual environment..."
source venv/bin/activate

# Install requirements
echo "[INFO] Checking / Installing dependencies from requirements.txt..."
pip install -r requirements.txt

# Run main application
echo ""
echo "[SUCCESS] Starting Infinix Hot 40i Voice Controller App..."
echo "======================================================="
python3 main.py
