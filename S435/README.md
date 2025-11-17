# Notification System Refactor Demo

This workspace contains two projects:
- Project_A_BaselineNotification: A synchronous, blocking notification server
- Project_B_RefactoredNotification: Async, queue-driven refactored notification server

To run both tests and generate a comparison report:
1. Ensure Python 3.10+ installed
2. Run `bash run_all.sh` (on Windows use WSL or adapt scripts to PowerShell) 

Check `results/` for logs and `shared/compare_report.md` for the comparison report.
