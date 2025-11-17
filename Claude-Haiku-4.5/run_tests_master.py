#!/usr/bin/env python3
"""
run_tests_master.py - Universal test execution script for both Windows and Unix
Executes all tests and generates comparison report.
"""

import subprocess
import sys
import json
import os
import time
from pathlib import Path
from datetime import datetime


def run_command(cmd, cwd=None, capture_output=True):
    """Run a command and return result"""
    try:
        result = subprocess.run(
            cmd,
            shell=True,
            cwd=cwd,
            capture_output=capture_output,
            text=True,
            timeout=600  # Increased from 300 to 600 seconds
        )
        return result.returncode, result.stdout, result.stderr
    except subprocess.TimeoutExpired:
        return 1, "", "Command timed out"
    except Exception as e:
        return 1, "", str(e)


def main():
    workspace_dir = Path(__file__).parent
    results_dir = workspace_dir / "results"
    results_dir.mkdir(exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    print("=" * 80)
    print("Notification System Refactoring - Evaluation Framework")
    print("Universal Test Execution Script")
    print("=" * 80)
    print()
    
    # Phase 1: Baseline Tests
    print("[Phase 1/3] Running Baseline System Tests...")
    print("-" * 80)
    
    baseline_project = workspace_dir / "Project_A_BaselineNotification"
    baseline_cmd = f"{sys.executable} tests/test_baseline.py"
    
    ret_code, stdout, stderr = run_command(baseline_cmd, cwd=baseline_project, capture_output=True)
    
    baseline_log = results_dir / f"log_baseline_{timestamp}.txt"
    with open(baseline_log, 'w') as f:
        f.write("STDOUT:\n")
        f.write(stdout)
        f.write("\n\nSTDERR:\n")
        f.write(stderr)
    
    if ret_code == 0:
        print("[OK] Baseline tests completed successfully")
        print(f"  Results: {baseline_project / 'results' / 'results_baseline.json'}")
    else:
        print("[FAIL] Baseline tests had errors")
        print(f"  Check log: {baseline_log}")
    
    print()
    
    # Phase 2: Refactored Tests
    print("[Phase 2/3] Running Refactored System Tests...")
    print("-" * 80)
    
    refactored_project = workspace_dir / "Project_B_RefactoredNotification"
    refactored_cmd = f"{sys.executable} tests/test_refactored.py"
    
    ret_code, stdout, stderr = run_command(refactored_cmd, cwd=refactored_project, capture_output=True)
    
    refactored_log = results_dir / f"log_refactored_{timestamp}.txt"
    with open(refactored_log, 'w') as f:
        f.write("STDOUT:\n")
        f.write(stdout)
        f.write("\n\nSTDERR:\n")
        f.write(stderr)
    
    if ret_code == 0:
        print("[OK] Refactored tests completed successfully")
        print(f"  Results: {refactored_project / 'results' / 'results_refactored.json'}")
    else:
        print("[FAIL] Refactored tests had errors")
        print(f"  Check log: {refactored_log}")
    
    print()
    
    # Phase 3: Generate Comparison Report
    print("[Phase 3/3] Generating Comparison Report...")
    print("-" * 80)
    
    report_cmd = f"{sys.executable} shared/generate_report.py {results_dir} {timestamp}"
    ret_code, stdout, stderr = run_command(report_cmd, cwd=workspace_dir, capture_output=True)
    
    if ret_code == 0:
        print("[OK] Comparison report generated successfully")
        print(f"  Report: {results_dir / 'compare_report.md'}")
    else:
        print("[FAIL] Report generation failed")
        print(stderr)
    
    # Print summary
    print()
    print("=" * 80)
    print("Test Execution Summary")
    print("=" * 80)
    print(f"Timestamp: {timestamp}")
    print(f"Results Directory: {results_dir}")
    print()
    
    # Try to load and display results
    baseline_results_file = baseline_project / "results" / "results_baseline.json"
    refactored_results_file = refactored_project / "results" / "results_refactored.json"
    
    try:
        with open(baseline_results_file) as f:
            baseline_results = json.load(f)
        
        with open(refactored_results_file) as f:
            refactored_results = json.load(f)
        
        print("Key Metrics Comparison:")
        print("-" * 80)
        
        baseline_stats = baseline_results.get('controller_stats', {})
        refactored_stats = refactored_results.get('service_stats', {})
        
        baseline_success = baseline_stats.get('success_rate', 0)
        refactored_success = refactored_stats.get('success_rate', 0)
        
        baseline_latency = baseline_stats.get('avg_latency_ms', 0)
        refactored_latency = refactored_stats.get('avg_latency_ms', 0)
        
        print(f"Success Rate:")
        print(f"  Baseline:   {baseline_success:.2f}%")
        print(f"  Refactored: {refactored_success:.2f}%")
        print()
        
        print(f"Average Latency (ms):")
        print(f"  Baseline:   {baseline_latency:.2f}ms")
        print(f"  Refactored: {refactored_latency:.2f}ms")
        print()
        
        print(f"Processed Messages:")
        print(f"  Baseline:   {baseline_stats.get('total_processed', 0)}")
        print(f"  Refactored: {refactored_stats.get('processed_count', 0)}")
        print()
        
    except Exception as e:
        print(f"Could not load results: {e}")
    
    print("=" * 80)
    print("\n[OK] Test execution completed!")
    print()
    
    return 0


if __name__ == '__main__':
    sys.exit(main())
