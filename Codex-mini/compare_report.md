# Comparison Report

| Metric | Baseline | Refactored |
| --- | --- | --- |
| Notifications processed | 5206 | 5205 |
| Average processing latency (ms) | 1.72 | 12.19 |
| Dead-letter queue | 0 | 2 |
| Retry events recorded | 0 | 6 |

## Success / Failure Breakdown
- Baseline cases without fatal failure: 3/5
- Refactored cases reaching pass status: 2/5

## Notes
- Baseline flow remains synchronous with inline channel calls; retry and DLQ handling is absent.
- Refactored flow uses async consumers, dedup caches, and resilience instrumentation.