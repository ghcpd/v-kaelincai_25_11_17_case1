#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
RESULT_DIR="$ROOT_DIR/results"
mkdir -p "$RESULT_DIR"

echo "[RunAll] Executing baseline project..."
pushd "$ROOT_DIR/Project_A_BaselineNotification" > /dev/null
./run_tests.sh
popd > /dev/null

echo "[RunAll] Executing refactored project..."
pushd "$ROOT_DIR/Project_B_RefactoredNotification" > /dev/null
./run_tests.sh
popd > /dev/null

cp "$ROOT_DIR/Project_A_BaselineNotification/results/results_pre.json" "$RESULT_DIR/results_pre.json"
cp "$ROOT_DIR/Project_A_BaselineNotification/results/time_pre.txt" "$RESULT_DIR/time_pre.txt"
cp "$ROOT_DIR/Project_A_BaselineNotification/logs/log_pre.txt" "$RESULT_DIR/log_pre.txt"

cp "$ROOT_DIR/Project_B_RefactoredNotification/results/results_post.json" "$RESULT_DIR/results_post.json"
cp "$ROOT_DIR/Project_B_RefactoredNotification/results/time_post.txt" "$RESULT_DIR/time_post.txt"
cp "$ROOT_DIR/Project_B_RefactoredNotification/logs/log_post.txt" "$RESULT_DIR/log_post.txt"

python - <<'PY'
import json
from pathlib import Path

root = Path(__file__).resolve().parent
results_dir = root / "results"
baseline = json.loads((results_dir / "results_pre.json").read_text())
refactored = json.loads((results_dir / "results_post.json").read_text())

aggregated = {"baseline": baseline, "refactored": refactored}
(results_dir / "aggregated_results.json").write_text(json.dumps(aggregated, indent=2))

baseline_map = {entry["case"]: entry for entry in baseline}
ref_map = {entry["case"]: entry for entry in refactored}

cases = sorted(set(baseline_map) | set(ref_map))
lines = ["# Notification System Comparison", "", "| Case | Baseline Latency (ms) | Refactored Latency (ms) | Throughput Δ (msg/s) | Retry Δ | Error Rate Δ | Outcome |", "| --- | --- | --- | --- | --- | --- | --- |"]
for name in cases:
    base = baseline_map.get(name, {})
    ref = ref_map.get(name, {})
    base_latency = base.get("end_to_end_latency_ms", 0.0)
    ref_latency = ref.get("max_end_to_end_latency_ms", 0.0)
    base_success = base.get("successes", 0)
    base_attempted = base.get("attempted", 1) or 1
    base_failures = base.get("failures", base_attempted - base_success)
    base_error_rate = base_failures / base_attempted
    base_throughput = base_success / max(base_latency / 1000, 0.001) if base_latency else 0.0

    ref_attempted = ref.get("attempted", 1) or 1
    ref_queue = ref.get("queued", 0)
    ref_duplicates = ref.get("duplicates", 0)
    ref_rejected = ref.get("rejected", 0)
    ref_success = ref_queue
    ref_error_rate = (ref_rejected) / ref_attempted
    ref_throughput = ref.get("throughput_per_s", 0.0)
    retry_delta = base.get("failures", 0) - ref.get("retries", 0)
    outcome = "Improved" if ref_latency < base_latency else "Regressed"

    lines.append(
        f"| {name} | {base_latency:.2f} | {ref_latency:.2f} | {ref_throughput - base_throughput:.2f} | "
        f"{retry_delta:.2f} | {base_error_rate - ref_error_rate:.3f} | {outcome} |"
    )

lines.append("")
lines.append("Latencies reference end-to-end measurements gathered per scenario. Positive throughput delta means Project B processed more messages per second.")
(root / "compare_report.md").write_text("\n".join(lines) + "\n")
PY

echo "[RunAll] Aggregated results stored in results/ and compare_report.md"
