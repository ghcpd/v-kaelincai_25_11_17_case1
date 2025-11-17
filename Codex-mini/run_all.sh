#!/usr/bin/env bash
set -euo pipefail
BASELINE_DIR="Project_A_BaselineNotification"
REFACTORED_DIR="Project_B_RefactoredNotification"

echo "Running baseline suite..."
"$BASELINE_DIR/run_tests.sh"

echo "Running refactored suite..."
"$REFACTORED_DIR/run_tests.sh"

RESULTS_DIR="$(pwd)/results"
mkdir -p "$RESULTS_DIR"

cp "$BASELINE_DIR/results/results_pre.json" "$RESULTS_DIR/results_pre.json"
cp "$BASELINE_DIR/logs/log_pre.txt" "$RESULTS_DIR/log_pre.txt"
cp "$BASELINE_DIR/time_pre.txt" "$RESULTS_DIR/time_pre.txt"

cp "$REFACTORED_DIR/results/results_post.json" "$RESULTS_DIR/results_post.json"
cp "$REFACTORED_DIR/logs/log_post.txt" "$RESULTS_DIR/log_post.txt"
cp "$REFACTORED_DIR/logs/channel_log_post.txt" "$RESULTS_DIR/channel_log_post.txt"
cp "$REFACTORED_DIR/logs/queue_timeline_post.txt" "$RESULTS_DIR/queue_timeline_post.txt"
cp "$REFACTORED_DIR/time_post.txt" "$RESULTS_DIR/time_post.txt"

python - <<'PY'
import json
from statistics import mean
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RESULTS_DIR = ROOT / "results"
baseline_path = RESULTS_DIR / "results_pre.json"
refactored_path = RESULTS_DIR / "results_post.json"

def extract_latency(dataset):
    latencies = []
    for case in dataset.get("cases", []):
        for metric in case.get("metrics", []):
            latencies.append(metric.get("processing_latency_ms", 0))
    return latencies

def sum_retries(dataset):
    return sum(
        metric.get("retries", 0)
        for case in dataset.get("cases", [])
        for metric in case.get("metrics", [])
    )

with open(baseline_path) as handle:
    baseline = json.load(handle)
with open(refactored_path) as handle:
    refactored = json.load(handle)

baseline_latencies = extract_latency(baseline)
refactored_latencies = extract_latency(refactored)

combined = {
    "baseline_notifications": baseline["aggregated"]["total_notifications"],
    "refactored_notifications": refactored["aggregate"]["total_processed"],
    "baseline_avg_latency_ms": mean(baseline_latencies) if baseline_latencies else 0,
    "refactored_avg_latency_ms": mean(refactored_latencies) if refactored_latencies else 0,
    "refactored_dead_letter": refactored["aggregate"]["dead_letter"],
    "refactored_retries": sum_retries(refactored),
}

with open(ROOT / "results" / "combined_results.json", "w") as handle:
    json.dump(combined, handle, indent=2)

lines = [
    "# Comparison Report",
    "",
    "| Metric | Baseline | Refactored |",
    "| --- | --- | --- |",
    f"| Notifications processed | {combined['baseline_notifications']} | {combined['refactored_notifications']} |",
    f"| Average processing latency (ms) | {combined['baseline_avg_latency_ms']:.2f} | {combined['refactored_avg_latency_ms']:.2f} |",
    f"| Dead-letter queue | 0 | {combined['refactored_dead_letter']} |",
    f"| Retry events recorded | 0 | {combined['refactored_retries']} |",
    "",
    "## Success / Failure Breakdown",
    f"- Baseline cases passed: {sum(1 for case in baseline.get('cases', []) if case.get('status')!='fail')}",
    f"- Refactored cases processed: {len(refactored.get('cases', []))}",
    "",
    "## Notes",
    "- Refactored pipeline leverages async routing, retries, and DLQ handling.",
    "- Baseline pipeline reports synchronous processing with inline channel delivery.",
]

with open(ROOT / "compare_report.md", "w", encoding="utf-8") as handle:
    handle.write("\n".join(lines))
PY
