import json
from statistics import mean
from pathlib import Path


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def compute_combined(baseline: dict, refactored: dict) -> dict:
    baseline_latencies = [
        metric.get("processing_latency_ms", 0)
        for case in baseline.get("cases", [])
        for metric in case.get("metrics", [])
    ]
    refactored_latencies = [
        metric.get("processing_latency_ms", 0)
        for case in refactored.get("cases", [])
        for metric in case.get("metrics", [])
    ]
    combined = {
        "baseline_notifications": baseline["aggregated"]["total_notifications"],
        "refactored_notifications": refactored["aggregate"]["total_processed"],
        "baseline_avg_latency_ms": mean(baseline_latencies) if baseline_latencies else 0,
        "refactored_avg_latency_ms": mean(refactored_latencies)
        if refactored_latencies
        else 0,
        "refactored_dead_letter": refactored["aggregate"]["dead_letter"],
        "refactored_retries": sum(
            metric.get("retries", 0)
            for case in refactored.get("cases", [])
            for metric in case.get("metrics", [])
        ),
        "baseline_successful_cases": sum(
            1 for case in baseline.get("cases", []) if case.get("status") != "fail"
        ),
        "refactored_successful_cases": sum(
            1 for case in refactored.get("cases", []) if case.get("status") == "pass"
        ),
    }
    return combined


def render_report(combined: dict, baseline: dict, refactored: dict) -> str:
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
        f"- Baseline cases without fatal failure: {combined['baseline_successful_cases']}/{len(baseline.get('cases', []))}",
        f"- Refactored cases reaching pass status: {combined['refactored_successful_cases']}/{len(refactored.get('cases', []))}",
        "",
        "## Notes",
        "- Baseline flow remains synchronous with inline channel calls; retry and DLQ handling is absent.",
        "- Refactored flow uses async consumers, dedup caches, and resilience instrumentation.",
    ]
    return "\n".join(lines)


def main():
    root = Path(__file__).resolve().parent
    results_dir = root / "results"
    baseline = load_json(results_dir / "results_pre.json")
    refactored = load_json(results_dir / "results_post.json")
    combined = compute_combined(baseline, refactored)
    (results_dir / "combined_results.json").write_text(
        json.dumps(combined, indent=2), encoding="utf-8"
    )
    (root / "compare_report.md").write_text(
        render_report(combined, baseline, refactored), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
