#!/bin/bash
echo "=================================================="
echo "Starting Migi AI PC Companion Link..."
echo "Make sure your Infinix phone is connected to the internet!"
echo "=================================================="
read -p "Enter your 6-digit Link Code (or press Enter for MIGI77): " code
if [ -z "$code" ]; then
    code="MIGI77"
fi
python3 migi_pc_client.py "$code"
