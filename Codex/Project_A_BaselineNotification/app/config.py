"""Configuration helpers for the baseline notification service."""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List


def _load_env_json(env_name: str) -> Dict[str, float]:
    raw = os.getenv(env_name)
    if not raw:
        return {}
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return {}


@dataclass
class Settings:
    """Holds runtime tunables for the synchronous service."""

    base_log_dir: Path = field(default_factory=lambda: Path(__file__).resolve().parents[1] / "logs")
    channel_latencies_ms: Dict[str, float] = field(
        default_factory=lambda: {"email": 50.0, "sms": 40.0, "websocket": 10.0}
    )
    channel_failures: Dict[str, List[str]] = field(default_factory=dict)
    validation_timeout_ms: float = 5.0

    def apply_env_overrides(self) -> None:
        latency_override = _load_env_json("TEST_CHANNEL_LATENCIES_MS")
        if latency_override:
            self.channel_latencies_ms.update(latency_override)

        failure_override = _load_env_json("TEST_CHANNEL_FAILURES")
        if failure_override:
            self.channel_failures.update(
                {name: list(map(str, pattern)) for name, pattern in failure_override.items()}
            )

    @property
    def log_file(self) -> Path:
        self.base_log_dir.mkdir(parents=True, exist_ok=True)
        return self.base_log_dir / "baseline_runtime.log"


def get_settings() -> Settings:
    settings = Settings()
    settings.apply_env_overrides()
    return settings
