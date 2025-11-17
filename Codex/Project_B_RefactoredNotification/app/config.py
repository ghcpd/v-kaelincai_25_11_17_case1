"""Settings for the refactored asynchronous service."""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List


def _json_env(env_name: str) -> Dict[str, object]:
    raw = os.getenv(env_name)
    if not raw:
        return {}
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return {}


@dataclass
class Settings:
    base_log_dir: Path = field(default_factory=lambda: Path(__file__).resolve().parents[1] / "logs")
    default_latency_ms: Dict[str, float] = field(
        default_factory=lambda: {"email": 15.0, "sms": 20.0, "websocket": 5.0}
    )
    default_failure_patterns: Dict[str, List[str]] = field(default_factory=dict)
    max_retries: int = 3
    retry_backoff_ms: float = 20.0
    dedup_window_seconds: float = 120.0
    num_consumers: int = int(os.getenv("NUM_CONSUMERS", "4"))

    def apply_overrides(self) -> None:
        latency_override = _json_env("TEST_CHANNEL_LATENCIES_MS")
        if latency_override:
            self.default_latency_ms.update({k: float(v) for k, v in latency_override.items()})
        failure_override = _json_env("TEST_CHANNEL_FAILURES")
        if failure_override:
            self.default_failure_patterns.update(
                {name: list(map(str, pattern)) for name, pattern in failure_override.items()}
            )

    @property
    def log_file(self) -> Path:
        self.base_log_dir.mkdir(parents=True, exist_ok=True)
        return self.base_log_dir / "refactored_runtime.log"


def get_settings() -> Settings:
    settings = Settings()
    settings.apply_overrides()
    return settings
