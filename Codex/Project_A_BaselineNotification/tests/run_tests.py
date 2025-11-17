"""Scenario runner for the baseline synchronous implementation."""
from __future__ import annotations

import json
import statistics
import time
from copy import deepcopy
from pathlib import Path
from typing import Dict, Iterable, List

from fastapi.testclient import TestClient

from app.notification_system import create_app


ROOT = Path(__file__).resolve().parents[2]
LOG_DIR = Path(__file__).resolve().parents[1] / "logs"
RESULTS_DIR = Path(__file__).resolve().parents[1] / "results"


def _load_test_data() -> List[Dict[str, object]]:
    data_path = ROOT / "test_data.json"
    with data_path.open() as handle:
        return json.load(handle)


def _expand_payloads(case: Dict[str, object]) -> Iterable[Dict[str, object]]:
    if "payloads" in case:
        yield from case["payloads"]
        return
    template = deepcopy(case.get("payload_template", {}))
    count = int(case.get("bulk_count", 0))
    base_id = template.get("notification_id", case["name"])
    for idx in range(count):
        payload = deepcopy(template)
        payload["notification_id"] = f"{base_id}_{idx}"
        yield payload


def main() -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    app = create_app()
    controller = app.state.controller
    client = TestClient(app)
    test_data = _load_test_data()

    log_lines: List[str] = []
    result_rows: List[Dict[str, object]] = []
    total_start = time.perf_counter()

    for case in test_data:
        controller.configure_scenario(
            channel_overrides=case.get("network"),
            initial_queue_depth=case["initial_state"]["queue_depth"],
        )
        case_start = time.perf_counter()
        successes = 0
        failures = 0
        processing_latencies: List[float] = []
        queue_graph = ""

        payloads = list(_expand_payloads(case))
        for payload in payloads:
            response = client.post("/notifications", json=payload)
            if response.status_code == 200:
                data = response.json()
                successes += 1
                processing_latencies.append(data["processing_latency_ms"])
                queue_graph = controller.queue.render()
            else:
                failures += 1
            log_lines.append(
                f"[baseline][{case['name']}] status={response.status_code} "
                f"id={payload.get('notification_id')} queue_graph={queue_graph}"
            )

        elapsed_ms = (time.perf_counter() - case_start) * 1000
        avg_processing = statistics.mean(processing_latencies) if processing_latencies else 0.0
        result_rows.append(
            {
                "case": case["name"],
                "attempted": len(payloads),
                "successes": successes,
                "failures": failures,
                "avg_processing_latency_ms": round(avg_processing, 3),
                "end_to_end_latency_ms": round(elapsed_ms, 3),
                "queue_graph": queue_graph,
                "expected_states": case["expected_flow"]["states"],
            }
        )

    total_elapsed = time.perf_counter() - total_start
    (LOG_DIR / "log_pre.txt").write_text("\n".join(log_lines) + "\n")
    (RESULTS_DIR / "results_pre.json").write_text(json.dumps(result_rows, indent=2))
    (RESULTS_DIR / "time_pre.txt").write_text(f"{total_elapsed:.4f}\n")


if __name__ == "__main__":
    main()
