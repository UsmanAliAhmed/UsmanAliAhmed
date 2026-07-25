@echo off
title Migi AI PC Companion
echo ==================================================
echo Starting Migi AI PC Companion Link...
echo Make sure your Infinix phone is connected to the internet!
echo ==================================================
set /p code="Enter your 6-digit Link Code (or press Enter for MIGI77): "
if "%code%"=="" set code=MIGI77
python migi_pc_client.py %code%
pause
