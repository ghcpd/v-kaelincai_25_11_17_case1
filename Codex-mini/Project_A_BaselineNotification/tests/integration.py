import json
import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from notification_service import BaselineNotificationController

REPO_ROOT = PROJECT_ROOT.parent
LOG_PATH = PROJECT_ROOT / "logs"
RESULTS_PATH = PROJECT_ROOT / "results"
LOG_PATH.mkdir(parents=True, exist_ok=True)
RESULTS_PATH.mkdir(parents=True, exist_ok=True)


def load_test_data():
    test_data_file = REPO_ROOT / "test_data.json"
    with open(test_data_file, "r", encoding="utf-8") as handle:
        return json.load(handle)


def build_targets(case):
    targets = []
    if case.get("channels"):
        for idx, channel in enumerate(case["channels"]):
            targets.append(
                {
                    "notification_id": f"{case['id']}_{channel}_{idx}",
                    "channel": channel,
                }
            )
        return targets
    notification_ids = case.get("notification_ids")
    channel = case["input"].get("channel")
    bulk_count = case.get("bulk_count", 0)
    if notification_ids:
        for nid in notification_ids:
            targets.append({"notification_id": nid, "channel": channel})
    elif bulk_count:
        for idx in range(bulk_count):
            targets.append({"notification_id": f"{case['id']}_{idx}", "channel": channel})
    else:
        targets.append({"notification_id": f"{case['id']}_0", "channel": channel})
    return targets


def run_case(controller, case):
    record = {
        "id": case["id"],
        "status": "pass",
        "errors": [],
        "metrics": [],
        "notifications": [],
    }
    targets = build_targets(case)
    for target in targets:
        payload = dict(case["input"])
        payload["notification_id"] = target["notification_id"]
        if target["channel"]:
            payload["channel"] = target["channel"]
        payload.setdefault("metadata", {})
        payload["simulation"] = case.get("simulation", {})
        start = time.time()
        try:
            controller.dispatch(payload)
            latency = (time.time() - start) * 1000.0
            record["metrics"].append(
                {
                    "queue_latency_ms": 0,
                    "processing_latency_ms": latency,
                    "end_to_end_latency_ms": latency,
                }
            )
            record["notifications"].append(target["notification_id"])
        except Exception as exc:
            latency = (time.time() - start) * 1000.0
            record["errors"].append(str(exc))
            record["status"] = "fail"
            record["metrics"].append(
                {
                    "queue_latency_ms": 0,
                    "processing_latency_ms": latency,
                    "end_to_end_latency_ms": latency,
                    "retries": 0,
                }
            )
            break
    return record


def main():
    controller = BaselineNotificationController()
    test_data = load_test_data()
    results = []
    start = time.time()
    for case in test_data:
        results.append(run_case(controller, case))
    duration = time.time() - start

    aggregated = {
        "total_cases": len(results),
        "duration_seconds": duration,
        "total_notifications": sum(len(case["metrics"]) for case in results),
    }

    results_payload = {
        "run": "baseline",
        "timestamp": time.time(),
        "aggregated": aggregated,
        "cases": results,
    }

    with open(RESULTS_PATH / "results_pre.json", "w", encoding="utf-8") as handle:
        json.dump(results_payload, handle, indent=2)
    with open(LOG_PATH / "log_pre.txt", "w", encoding="utf-8") as handle:
        handle.write("\n".join(controller.recent_events()))
    with open(PROJECT_ROOT / "time_pre.txt", "w", encoding="utf-8") as handle:
        handle.write(f"total_duration_seconds: {duration:.3f}\n")
    print("Baseline integration complete", results_payload["aggregated"])


if __name__ == "__main__":
    main()
