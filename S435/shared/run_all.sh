#!/usr/bin/env bash
set -e
ROOT=$(pwd)

# Project A
echo "Running Project A baseline tests..."
(cd Project_A_BaselineNotification && bash run_tests.sh) | tee $ROOT/results/run_A.txt

# Project B
echo "Running Project B refactored tests..."
(cd Project_B_RefactoredNotification && bash run_tests.sh) | tee $ROOT/results/run_B.txt

# Run shared behavior tests
# start both servers
uvicorn -k uvloop app:app --cwd Project_A_BaselineNotification --port 8000 > /tmp/pre.log 2>&1 &
PID_A=$!
uvicorn -k uvloop app:app --cwd Project_B_RefactoredNotification --port 8001 > /tmp/post.log 2>&1 &
PID_B=$!
sleep 1
python shared/scripts/run_tests_with_data.py | tee $ROOT/results/functional_compare.txt
kill $PID_A || true
kill $PID_B || true

# Aggregate
mkdir -p results
cp Project_A_BaselineNotification/results/* results/ || true
cp Project_B_RefactoredNotification/results/* results/ || true
python shared/compare_results.py

echo "Compare report generated as shared/compare_report.md"


echo "Compare report generated as compare_report.md"
