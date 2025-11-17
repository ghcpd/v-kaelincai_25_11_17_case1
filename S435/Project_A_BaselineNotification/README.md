# Project A - Baseline Notification System

Synchronous, blocking notification system built with FastAPI.

Run:
1. Create venv and install dependencies: `./setup.sh`
2. Start the server: `uvicorn app:app --reload`
3. Run tests: `./run_tests.sh`

This project intentionally has simple, blocking behavior and no queueing or retry logic.
