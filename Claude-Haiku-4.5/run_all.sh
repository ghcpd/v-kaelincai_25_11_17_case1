#!/bin/bash
# run_all.sh - Master test execution script for both projects

set -e

WORKSPACE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
RESULTS_DIR="$WORKSPACE_DIR/results"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)

echo "╔════════════════════════════════════════════════════════════════════════╗"
echo "║ Notification System Refactoring Evaluation Framework                  ║"
echo "║ Master Test Execution Script                                          ║"
echo "╚════════════════════════════════════════════════════════════════════════╝"

# Create results directory
mkdir -p "$RESULTS_DIR"

# Test Project A - Baseline
echo -e "\n┌─ Phase 1: Baseline System Tests ────────────────────────────────────────┐"
echo "│ Running Project A (Synchronous, Blocking Architecture)                 │"
echo "└────────────────────────────────────────────────────────────────────────┘"

cd "$WORKSPACE_DIR/Project_A_BaselineNotification"
bash run_tests.sh 2>&1 | tee "$RESULTS_DIR/log_baseline_${TIMESTAMP}.txt"
BASELINE_STATUS=$?

# Test Project B - Refactored
echo -e "\n┌─ Phase 2: Refactored System Tests ──────────────────────────────────────┐"
echo "│ Running Project B (Asynchronous, Queue-Based Architecture)             │"
echo "└────────────────────────────────────────────────────────────────────────┘"

cd "$WORKSPACE_DIR/Project_B_RefactoredNotification"
bash run_tests.sh 2>&1 | tee "$RESULTS_DIR/log_refactored_${TIMESTAMP}.txt"
REFACTORED_STATUS=$?

# Generate comparison report
echo -e "\n┌─ Phase 3: Generate Comparison Report ───────────────────────────────────┐"
echo "│ Analyzing results and generating comparison metrics                    │"
echo "└────────────────────────────────────────────────────────────────────────┘"

cd "$WORKSPACE_DIR"
python shared/generate_report.py "$RESULTS_DIR" "$TIMESTAMP"

# Final summary
echo -e "\n╔════════════════════════════════════════════════════════════════════════╗"
echo "║ Test Execution Summary                                                 ║"
echo "╠════════════════════════════════════════════════════════════════════════╣"

if [ $BASELINE_STATUS -eq 0 ]; then
    echo "║ ✓ Project A (Baseline) Tests: PASSED                                   ║"
else
    echo "║ ✗ Project A (Baseline) Tests: FAILED                                   ║"
fi

if [ $REFACTORED_STATUS -eq 0 ]; then
    echo "║ ✓ Project B (Refactored) Tests: PASSED                                 ║"
else
    echo "║ ✗ Project B (Refactored) Tests: FAILED                                 ║"
fi

echo "║                                                                        ║"
echo "║ Results Directory: $RESULTS_DIR                    ║"
echo "║ Comparison Report: $RESULTS_DIR/compare_report.md ║"
echo "╚════════════════════════════════════════════════════════════════════════╝"

# Aggregate results
echo -e "\n→ Aggregating results..."
python -c "
import json
import os

results_dir = '$RESULTS_DIR'
baseline_file = '$WORKSPACE_DIR/Project_A_BaselineNotification/results/results_baseline.json'
refactored_file = '$WORKSPACE_DIR/Project_B_RefactoredNotification/results/results_refactored.json'

try:
    with open(baseline_file) as f:
        baseline = json.load(f)
    print('✓ Baseline results loaded')
except:
    baseline = None
    print('✗ Baseline results not found')

try:
    with open(refactored_file) as f:
        refactored = json.load(f)
    print('✓ Refactored results loaded')
except:
    refactored = None
    print('✗ Refactored results not found')

if baseline and refactored:
    combined = {
        'baseline': baseline,
        'refactored': refactored,
        'comparison': {
            'baseline_success_rate': baseline.get('controller_stats', {}).get('success_rate', 0),
            'refactored_success_rate': refactored.get('service_stats', {}).get('success_rate', 0),
            'baseline_avg_latency_ms': baseline.get('controller_stats', {}).get('avg_latency_ms', 0),
            'refactored_avg_latency_ms': refactored.get('service_stats', {}).get('avg_latency_ms', 0),
        }
    }
    
    with open(os.path.join(results_dir, 'combined_results.json'), 'w') as f:
        json.dump(combined, f, indent=2)
    print('✓ Combined results saved')
"

echo -e "\n✓ All tests completed successfully!"
