#!/bin/bash
# run_tests.sh for Project B - Refactored Notification System

echo "=========================================="
echo "Project B - Refactored Notification System"
echo "Test Execution Script"
echo "=========================================="

# Setup
echo -e "\n[1/3] Setting up environment..."
if [ ! -d "venv" ]; then
    python -m venv venv
fi

# Activate venv
source venv/Scripts/activate 2>/dev/null || source venv/bin/activate

# Install dependencies
pip install -q -r requirements.txt 2>/dev/null

# Run tests
echo -e "\n[2/3] Running unit tests..."
python tests/test_refactored.py

# Check results
echo -e "\n[3/3] Test execution completed"
echo "Results saved to: results/results_refactored.json"
echo "Logs saved to: logs/"

echo -e "\n=========================================="
echo "✓ Refactored tests completed"
echo "=========================================="
