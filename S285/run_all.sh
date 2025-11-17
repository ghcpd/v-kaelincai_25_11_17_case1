#!/usr/bin/env bash
set -e
ROOT=$(pwd)
mkdir -p results

# Run baseline tests
cd Project_A_BaselineNotification
./run_tests.sh > "$ROOT/results/log_pre.txt" 2>&1 || true

# Run refactored tests
cd "$ROOT/Project_B_RefactoredNotification"
./run_tests.sh > "$ROOT/results/log_post.txt" 2>&1 || true

# Aggregate simple metrics: counts of tests run
python - <<PY
import re
import pathlib
p = pathlib.Path('results')
pre = open(p/'log_pre.txt').read() if (p/'log_pre.txt').exists() else ''
post = open(p/'log_post.txt').read() if (p/'log_post.txt').exists() else ''

print('--- Baseline Log Snippet ---')
print('\n'.join(pre.splitlines()[-20:]))
print('--- Refactored Log Snippet ---')
print('\n'.join(post.splitlines()[-20:]))
PY

# Finalize
cp Project_A_BaselineNotification/tests/test_baseline.py results || true
cp Project_B_RefactoredNotification/tests/test_refactor.py results || true

echo "Comparison complete. Logs in results/"
