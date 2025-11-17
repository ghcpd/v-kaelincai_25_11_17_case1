# High-Throughput Notification Refactor Experiment

This workspace captures both the **baseline synchronous** notification implementation and a **refactored async pipeline** with modular services, queueing, retries, and monitoring. Everything can be executed end-to-end via `run_all.sh`, which drives the per-project `run_tests.sh` scripts, aggregates results, and produces `compare_report.md`.

## Structure

- `Project_A_BaselineNotification`: controller-driven API writes directly to channel adapters with blocking delivery.
- `Project_B_RefactoredNotification`: modular services (`NotificationService`, `MessageRouter`, `ChannelAdapters`) running on asyncio queues with retry/dedup/DLQ support.
- Shared artifacts: `test_data.json`, `run_all.sh`, `compare_report.md`, and combined `results/` output.

## Running the suites

1. Ensure dependencies are installed by running each project’s `setup.sh` scripts or simply:
   ```
   ./run_all.sh
   ```
2. `run_all.sh` will execute:
   - `Project_A_BaselineNotification/run_tests.sh` (baseline unit + integration tests)
   - `Project_B_RefactoredNotification/run_tests.sh` (refactored unit + integration tests)
   - copy all artifacts to `results/`
   - generate `results/combined_results.json` and `compare_report.md`

You can also run each project individually from its folder:
```
cd Project_A_BaselineNotification && ./run_tests.sh
cd Project_B_RefactoredNotification && ./run_tests.sh
```

## Configuring queue engines & concurrency

- The refactored `NotificationService` emulates Redis/Kafka behavior through `asyncio.Queue`. Horizontal scalability is exercised by starting multiple consumer workers.
- Control concurrency via the `NOTIFY_CONCURRENCY` environment variable before invoking the refactored integration harness (default `4`):
  ```
  NOTIFY_CONCURRENCY=8 python Project_B_RefactoredNotification/tests/integration.py
  ```
- To align with real queue engines, you can replace the in-memory queue in `services/notification_service.py` with `aioredis`, `aiokafka`, or `aio_pika` client calls inside `_consumer`.

## Simulating channel delays and failures

- `test_data.json` pairs each case with a `simulation` map: set `delay_ms`, toggle `fail`, or inject metadata to exercise timeouts, retries, and DLQ behavior.
- Channel adapters in `channel_adapters/` emit failure for missing payload keys, honoring the `fail` flag and `delay_ms` to mimic network latency.
- To test provider throttling, extend `test_data.json` entries with `burst_delay_sec` or metadata fields that your controller/service interprets before calling adapters.

## Test cases detail

1. **standard_notification**: ensures synchronous enqueue → delivery path with <150ms latency simulated via `delay_ms`.
2. **multi_channel_routing**: dispatches to email, SMS, and WebSocket adapters in one shot, confirming router plug-in behavior.
3. **high_throughput_load**: submits ≥5,000 WebSocket events to validate concurrency and throughput metrics.
4. **malformed_inputs**: omits the `channel` field to trigger validation failures and ensure the controller surfaces the error.
5. **channel_failure_and_dedup**: causes email adapter failure, exercises retries up to `max_attempts`, ensures DLQ capture, and verifies deduplication logic for repeated IDs.

Each test records the initial system state, simulated channel behavior, intermediate queue events, and final assertions in `results_pre.json` / `results_post.json`.

## Common pitfalls

- **Race conditions** between fast producers and slow consumers: use `queue.join()` and `task_done()` as shown in `NotificationService`.
- **Retry storms** when multiple consumers aggressively requeue failed messages: back off via `retry_delay` and limit `max_attempts`.
- **Message duplication** if deduplication caches expire too early; tune `dedup_ttl` if using distributed caches like Redis Streams’ `XCLAIM`.
- **Slow consumer bottlenecks** cause queue accumulation—monitor `queue.qsize()` via the timeline log (`logs/queue_timeline_post.txt`) and scale workers via `NOTIFY_CONCURRENCY`.

## Limitations

- Channels and queue engines are mocked with in-memory adapters. Real providers (e.g., SMTP, Twilio, WebSocket gateways) will behave differently under network partitions and authentication requirements.
- Performance metrics (latency, throughput) are synthetic and should be validated with actual infrastructure (Redis Stream, Kafka, or RabbitMQ clusters) before production rollout.
