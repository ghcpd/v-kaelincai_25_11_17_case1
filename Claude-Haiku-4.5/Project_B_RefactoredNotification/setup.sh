#!/bin/bash
# setup.sh for Project B - Refactored Notification System

echo "=========================================="
echo "Setting up Project B - Refactored"
echo "=========================================="

# Create Python virtual environment
echo "Creating virtual environment..."
python -m venv venv

# Activate virtual environment
echo "Activating virtual environment..."
source venv/Scripts/activate 2>/dev/null || source venv/bin/activate

# Install dependencies
echo "Installing dependencies..."
pip install -q -r requirements.txt

echo "✓ Setup complete"
echo "To activate the environment, run: source venv/bin/activate"
