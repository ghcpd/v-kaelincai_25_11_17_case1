@echo off
REM run_all.bat - Master test execution script for Windows

setlocal enabledelayedexpansion

echo.
echo ============================================================================
echo Notification System Refactoring - Evaluation Framework
echo Master Test Execution Script (Windows)
echo ============================================================================
echo.

REM Create results directory
if not exist "results" mkdir results
cd results

REM Get timestamp
for /f "tokens=2-4 delims=/ " %%a in ('date /t') do (set mydate=%%c%%a%%b)
for /f "tokens=1-2 delims=/:" %%a in ('time /t') do (set mytime=%%a%%b)
set timestamp=%mydate%_%mytime%

echo [Phase 1] Running Baseline System Tests...
cd ..\Project_A_BaselineNotification
call python tests\test_baseline.py > ..\results\log_baseline_%timestamp%.txt 2>&1
if !errorlevel! equ 0 (
    echo ✓ Baseline tests completed
) else (
    echo ✗ Baseline tests failed
)

echo.
echo [Phase 2] Running Refactored System Tests...
cd ..\Project_B_RefactoredNotification
call python tests\test_refactored.py > ..\results\log_refactored_%timestamp%.txt 2>&1
if !errorlevel! equ 0 (
    echo ✓ Refactored tests completed
) else (
    echo ✗ Refactored tests failed
)

echo.
echo [Phase 3] Generating Comparison Report...
cd ..
python shared\generate_report.py results %timestamp%

echo.
echo ============================================================================
echo Test Execution Complete
echo Results directory: %cd%\results
echo Comparison Report: %cd%\results\compare_report.md
echo ============================================================================
echo.

pause
