"""Scenario runner for the refactored asynchronous implementation."""
from __future__ import annotations

import asyncio
import json
import statistics
import time
from copy import deepcopy
from pathlib import Path
from typing import Dict, Iterable, List

import httpx

from app.notification_service import create_app


ROOT = Path(__file__).resolve().parents[2]
LOG_DIR = Path(__file__).resolve().parents[1] / "logs"
RESULTS_DIR = Path(__file__).resolve().parents[1] / "results"


def _load_test_data() -> List[Dict[str, object]]:
    with (ROOT / "test_data.json").open() as handle:
        return json.load(handle)


def _expand_payloads(case: Dict[str, object]) -> Iterable[Dict[str, object]]:
    if "payloads" in case:
        yield from case["payloads"]
    else:
        template = deepcopy(case.get("payload_template", {}))
        count = int(case.get("bulk_count", 0))
        base_id = template.get("notification_id", case["name"])
        for idx in range(count):
            payload = deepcopy(template)
            payload["notification_id"] = f"{base_id}_{idx}"
            yield payload


async def _dispatch_payloads(client: httpx.AsyncClient, payloads: List[Dict[str, object]]) -> List[httpx.Response]:
    responses: List[httpx.Response] = []
    batch_size = 250
    for start in range(0, len(payloads), batch_size):
        batch = payloads[start : start + batch_size]
        tasks = [client.post("/notifications", json=payload) for payload in batch]
        responses.extend(await asyncio.gather(*tasks))
    return responses


async def _wait_for_processing(service, expected_ids: List[str], start_index: int) -> List[object]:
    deadline = time.perf_counter() + 10.0
    expected = set(expected_ids)
    while time.perf_counter() < deadline:
        metrics_slice = service.router.processed[start_index:]
        seen = {m.notification_id for m in metrics_slice}
        if expected.issubset(seen):
            return metrics_slice
        await asyncio.sleep(0.05)
    return service.router.processed[start_index:]


async def main() -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    app = create_app()
    service = app.state.service
    test_data = _load_test_data()
    log_lines: List[str] = []
    result_rows: List[Dict[str, object]] = []
    total_start = time.perf_counter()

    async with httpx.AsyncClient(app=app, base_url="http://testserver") as client:
        for case in test_data:
            service.configure_scenario(
                channel_overrides=case.get("network"),
                initial_queue_depth=case["initial_state"]["queue_depth"],
                cached_duplicates=case["initial_state"].get("dedup_cache"),
            )
            payloads = list(_expand_payloads(case))
            case_start = time.perf_counter()
            start_metrics_index = len(service.router.processed)
            start_dead_letter = len(service.queue.dead_letter)
            responses = await _dispatch_payloads(client, payloads)

            queued = 0
            duplicates = 0
            rejected = 0
            expected_ids: List[str] = []
            for payload, response in zip(payloads, responses):
                if response.status_code == 200:
                    status = response.json()["status"]
                    if status == "queued":
                        queued += 1
                        expected_ids.append(payload["notification_id"])
                    elif status == "duplicate":
                        duplicates += 1
                else:
                    rejected += 1
                log_lines.append(
                    f"[refactored][{case['name']}] id={payload.get('notification_id')} status={response.status_code} "
                    f"queue_depth={service.queue.qsize()}"
                )

            metrics_slice = await _wait_for_processing(service, expected_ids, start_metrics_index)

            queue_latencies = [m.queue_latency_ms for m in metrics_slice]
            processing_latencies = [m.processing_latency_ms for m in metrics_slice]
            retries = sum(m.retries for m in metrics_slice)
            successes = len([m for m in metrics_slice if m.status in {"success", "retrying"}])
            dead_letters = len(service.queue.dead_letter) - start_dead_letter

            elapsed_ms = (time.perf_counter() - case_start) * 1000
            throughput = (successes / (elapsed_ms / 1000)) if elapsed_ms else 0.0
            result_rows.append(
                {
                    "case": case["name"],
                    "attempted": len(payloads),
                    "queued": queued,
                    "duplicates": duplicates,
                    "rejected": rejected,
                    "avg_queue_latency_ms": round(statistics.mean(queue_latencies), 3) if queue_latencies else 0.0,
                    "avg_processing_latency_ms": round(statistics.mean(processing_latencies), 3)
                    if processing_latencies
                    else 0.0,
                    "max_end_to_end_latency_ms": round(max(processing_latencies + queue_latencies), 3)
                    if processing_latencies or queue_latencies
                    else 0.0,
                    "throughput_per_s": round(throughput, 2),
                    "retries": retries,
                    "dead_letters": dead_letters,
                    "queue_graph": service.queue.render_depth_graph(),
                    "expected_states": case["expected_flow"]["states"],
                }
            )

    total_elapsed = time.perf_counter() - total_start
    (LOG_DIR / "log_post.txt").write_text("\n".join(log_lines) + "\n")
    (RESULTS_DIR / "results_post.json").write_text(json.dumps(result_rows, indent=2))
    (RESULTS_DIR / "time_post.txt").write_text(f"{total_elapsed:.4f}\n")


if __name__ == "__main__":
    asyncio.run(main())
