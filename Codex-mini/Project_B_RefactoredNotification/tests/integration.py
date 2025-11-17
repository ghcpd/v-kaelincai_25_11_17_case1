import asyncio
import json
import os
import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from services.notification_service import NotificationService
REPO_ROOT = PROJECT_ROOT.parent
LOG_PATH = PROJECT_ROOT / "logs"
RESULTS_PATH = PROJECT_ROOT / "results"
LOG_PATH.mkdir(parents=True, exist_ok=True)
RESULTS_PATH.mkdir(parents=True, exist_ok=True)


def load_test_data():
    test_data_file = REPO_ROOT / "test_data.json"
    with open(test_data_file, "r", encoding="utf-8") as handle:
        return json.load(handle)


async def run_case(service: NotificationService, case: dict) -> dict:
    durations = []
    start_metrics = len(service.metrics)
    start_dlq = len(service.dead_letter)
    def build_targets():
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

    timeline_entry = {
        "case": case["id"],
        "pre_queue": service.queue.qsize(),
        "notifications_enqueued": 0,
    }
    responses = []
    targets = build_targets()

    for target in targets:
        request = dict(case["input"])
        request["notification_id"] = target["notification_id"]
        if target["channel"]:
            request["channel"] = target["channel"]
        request.setdefault("metadata", {})
        request["simulation"] = case.get("simulation", {})
        try:
            response = await service.send_notification(request)
            responses.append(
                {"notification_id": target["notification_id"], "status": response["status"]}
            )
        except Exception as exc:
            responses.append(
                {
                    "notification_id": target["notification_id"],
                    "status": "error",
                    "error": str(exc),
                }
            )
        timeline_entry["notifications_enqueued"] += 1
        delay_between = case.get("burst_delay_sec", 0)
        if delay_between:
            await asyncio.sleep(delay_between)
    await service.queue.join()
    end_metrics = [dict(entry) for entry in service.metrics[start_metrics:]]
    new_dead_letter = [dict(entry) for entry in service.dead_letter[start_dlq:]]
    timeline_entry["post_queue"] = service.queue.qsize()
    timeline_entry["processed"] = len(end_metrics)
    has_errors = any(resp.get("status") == "error" for resp in responses)
    status = "fail" if has_errors else ("partial" if new_dead_letter else "pass")
    return {
        "case_id": case["id"],
        "responses": responses,
        "metrics": end_metrics,
        "dead_letter": new_dead_letter,
        "timeline": timeline_entry,
        "expected": case.get("expected", {}),
        "status": status,
    }


async def main_async():
    concurrency = int(os.getenv("NOTIFY_CONCURRENCY", "4"))
    service = NotificationService(concurrency=concurrency)
    await service.start()
    test_data = load_test_data()

    case_results = []
    start_time = time.time()
    for case in test_data:
        result = await run_case(service, case)
        case_results.append(result)
    total_duration = time.time() - start_time
    await service.stop()

    aggregate = {
        "total_cases": len(case_results),
        "total_processed": sum(len(r["metrics"]) for r in case_results),
        "dead_letter": len(service.dead_letter),
        "duplicates": sum(
            1 for event in service.event_log if event.startswith("dedup")
        ),
        "duration_seconds": total_duration,
    }

    final_payload = {
        "run": "refactored",
        "timestamp": time.time(),
        "aggregate": aggregate,
        "cases": case_results,
    }

    with open(RESULTS_PATH / "results_post.json", "w", encoding="utf-8") as handle:
        json.dump(final_payload, handle, indent=2)

    with open(PROJECT_ROOT / "time_post.txt", "w", encoding="utf-8") as handle:
        handle.write(f"total_duration_seconds: {total_duration:.3f}\n")

    with open(LOG_PATH / "log_post.txt", "w", encoding="utf-8") as handle:
        for case in case_results:
            handle.write(
                f"{case['case_id']}: processed={len(case['metrics'])} dead_letter={len(case['dead_letter'])}\n"
            )

    with open(LOG_PATH / "channel_log_post.txt", "w", encoding="utf-8") as handle:
        handle.write("\n".join(service.event_log))

    with open(LOG_PATH / "queue_timeline_post.txt", "w", encoding="utf-8") as handle:
        for case in case_results:
            timeline = case["timeline"]
            handle.write(
                f"{timeline['case']} | pre_queue={timeline['pre_queue']} | post_queue={timeline['post_queue']} | notifications={timeline['notifications_enqueued']} | processed={timeline['processed']}\n"
            )

    print("Refactored integration complete, aggregate", aggregate)


def main():
    asyncio.run(main_async())


if __name__ == "__main__":
    main()
