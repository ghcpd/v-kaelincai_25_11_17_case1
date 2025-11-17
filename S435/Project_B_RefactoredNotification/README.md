# Project B - Refactored Notification System

This project implements an async, queue-based notification pipeline with:
- NotificationService
- InMemoryQueue (can be replaced with Redis/Kafka)
- Channel adapters (Email, SMS, WebSocket)
- Deduplication and retry logic with dead-letter queue (DLQ)
- Horizontal scalability through multiple workers

Run:
1. Create venv and install dependencies: `./setup.sh`
2. Start server: `uvicorn app:app --reload --port 8001`
3. Run tests: `./run_tests.sh`

Configuration for adapters is in channels/*.py. You can simulate latency and failure with environment variables or by editing adapter settings.
