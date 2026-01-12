@REM =============================================================================
@REM Quick Start Guide - Run the Complete Notification System Evaluation
@REM =============================================================================
@REM
@REM This batch file demonstrates the simplest way to run the complete 
@REM notification system refactoring evaluation framework.
@REM
@REM What it does:
@REM   1. Executes baseline (synchronous) system tests
@REM   2. Executes refactored (asynchronous) system tests
@REM   3. Generates comparison report
@REM   4. Displays performance metrics
@REM
@REM Expected output:
@REM   - results/compare_report.md
@REM   - results/log_baseline_*.txt
@REM   - results/log_refactored_*.txt
@REM
@REM Expected duration: 5-10 minutes
@REM
@REM =============================================================================

@echo off
cls
echo.
echo ============================================================================
echo Notification System Refactoring Evaluation Framework
echo Quick Start - Complete Test Execution
echo ============================================================================
echo.
echo This will run:
echo   [1] Baseline System Tests (Synchronous, Blocking)
echo   [2] Refactored System Tests (Asynchronous, Queue-based)
echo   [3] Comparison Report Generation
echo.
echo Expected duration: 5-10 minutes
echo Output location: results/compare_report.md
echo.
echo Starting...
echo.
pause

python run_tests_master.py

echo.
echo ============================================================================
echo Test execution complete!
echo ============================================================================
echo.
echo Results:
echo   - Comparison Report: results/compare_report.md
echo   - Baseline Results: Project_A_BaselineNotification/results/
echo   - Refactored Results: Project_B_RefactoredNotification/results/
echo   - Test Logs: results/log_*.txt
echo.
echo Next: Open results/compare_report.md to view the complete analysis
echo.
pause
