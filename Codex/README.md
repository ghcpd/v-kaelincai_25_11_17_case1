# Refactored Notification System Evaluation

This workspace contains two independent Python projects that model before/after implementations of a high-throughput notification platform. Project **A** is a synchronous, tightly coupled baseline. Project **B** is a refactored asynchronous system with queue-driven routing, retry logic, deduplication, and mock channel adapters. Shared artifacts at the repository root drive reproducible experiments and comparisons.

## Repository Layout
- `Project_A_BaselineNotification/` – legacy synchronous API and inline channel integrations.
- `Project_B_RefactoredNotification/` – modular asynchronous pipeline backed by in-memory mock Redis Stream semantics.
- `test_data.json` – master scenario definitions used by both projects.
- `run_all.sh` – orchestrates both environments, aggregates metrics, and creates comparison artifacts.
- `compare_report.md` – populated by `run_all.sh` with latency/throughput findings.
- `results/` – consolidated result bundles from the latest run.

## Running the Experiments
The scripts assume Bash-compatible shells. On Windows, run them inside WSL or Git Bash.

1. Execute `./run_all.sh`. The script sequentially triggers:
   - `Project_A_BaselineNotification/run_tests.sh`
   - `Project_B_RefactoredNotification/run_tests.sh`
2. Each project script:
   - Creates an isolated venv and installs dependencies declared in `requirements.txt`.
   - Runs `setup.sh` to prepare mock services.
   - Executes unit + integration tests (`pytest`) and scenario runners (`python tests/run_tests.py`).
   - Collects `results_*.json`, `log_*.txt`, `time_*.txt`, and ASCII queue depth timelines.
3. `run_all.sh` parses both result files, merges metrics into `results/aggregated_results.json`, and writes `compare_report.md`.

To run a single project manually:
```bash
cd Project_A_BaselineNotification
./run_tests.sh
```
The same steps apply to Project B.

## Queue and Channel Configuration
- **Queue engines**: Project A uses a no-op synchronous stub to highlight limitations. Project B ships with `MockRedisStream` that mimics Redis Stream semantics, supports horizontal consumers, retry policies, deduplication windows, and a dead-letter queue persisted to `results/`.
- **Channel adapters**: Both projects include mock Email/SMS/WebSocket adapters with configurable latency/failure patterns. Adjust `tests/scenario_config.py` or override values through `TEST_CHANNEL_LATENCIES_MS` and `TEST_CHANNEL_FAILURES` environment variables (comma-separated JSON).
- **Failure simulation**: Each test case in `test_data.json` declares provider outages, throttling, or malformed payloads. The runner injects these behaviors before invoking the API.

## Test Cases
`test_data.json` enumerates at least five scenarios:
1. Standard notification dispatch (enqueue → consume → route → send).
2. Multi-channel push with Email/SMS/WebSocket targets.
3. High-concurrency scenario (≥5K messages/s synthetic load).
4. Malformed payload coverage (missing fields, nested metadata corruption).
5. Channel failure simulation leading to retries and dead-letter handling.
6. Idempotency verification with duplicate `notification_id`.

Each entry specifies initial queue/cache state, simulated network responses, expected intermediate states, latency thresholds, retry counts, and final assertions. The runners produce `results_pre.json` and `results_post.json` with computed queue latency, processing latency, end-to-end latency, retry totals, throughput, and error rates.

## Common Pitfalls & Mitigations
- **Race conditions**: Project B protects consumer state with asyncio Locks and avoids shared mutable state outside of thread-safe structures.
- **Retry storms**: Back-off intervals and dead-letter routing prevent unbounded re-queues when a provider is unhealthy.
- **Message duplication**: Deduplication caches enforce idempotency by notification ID with expirations configurable via environment variables.
- **Slow consumer bottlenecks**: Horizontal consumer tasks scale via `NUM_CONSUMERS` env var; performance tests verify throughput at 10k msg/s.

## Limitations
- Channel mocks simplify real-world SMTP/SMS/WebSocket APIs. They focus on latency/failure characteristics rather than protocol fidelity.
- Queue depth graphs are ASCII renderings and do not replace full observability stacks.
- The high-load scenario uses synthetic workloads designed for CI friendliness; production deployments require tuning for actual throughput.

## Output Artifacts
After `run_all.sh` completes, inspect:
- `results_pre.json`, `results_post.json` – project-specific metrics.
- `results/log_pre.txt`, `results/log_post.txt` – chronological traces, queue graphs, retry logs.
- `results/time_pre.txt`, `results/time_post.txt` – total execution times.
- `results/aggregated_results.json` – merged dataset.
- `compare_report.md` – human-readable summary of success/failure, latency improvements, throughput deltas, retry counts, and error rate changes.

These deliverables ensure reproducibility and allow stakeholders to evaluate correctness, robustness, and performance improvements between the baseline and refactored architectures.
