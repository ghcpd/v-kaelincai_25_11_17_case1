"""Mock synchronous channel adapters used by the baseline implementation."""
from __future__ import annotations

import time
from collections import defaultdict
from typing import Dict, Iterable, Optional

from .config import Settings


class ChannelSendError(Exception):
    """Raised when the mock provider reports an error."""


class ChannelBehaviorController:
    """Keeps track of latency/failure overrides per test scenario."""

    def __init__(self, settings: Settings):
        self._settings = settings
        self._overrides: Dict[str, Dict[str, object]] = {}
        self._invocation_index = defaultdict(int)

    def configure(self, overrides: Optional[Dict[str, Dict[str, object]]]) -> None:
        self._overrides = overrides or {}
        self._invocation_index.clear()

    def _get_behavior(self, channel: str) -> Dict[str, object]:
        behavior = dict(latency_ms=self._settings.channel_latencies_ms.get(channel, 25.0))
        behavior.update(self._overrides.get(channel, {}))
        return behavior

    def simulate_send(self, channel: str) -> None:
        behavior = self._get_behavior(channel)
        latency_ms = float(behavior.get("latency_ms", 10.0))
        if latency_ms > 0:
            time.sleep(latency_ms / 1000.0)

        pattern: Iterable[str] = behavior.get("failure_pattern", []) or []
        index = self._invocation_index[channel]
        self._invocation_index[channel] += 1

        outcome = None
        if index < len(pattern):
            outcome = pattern[index]

        if outcome and outcome != "recover":
            raise ChannelSendError(f"{channel} failed with simulated outcome '{outcome}'")


class EmailChannel:
    def __init__(self, behavior: ChannelBehaviorController):
        self.behavior = behavior

    def send(self, notification: Dict[str, object]) -> Dict[str, object]:
        self.behavior.simulate_send("email")
        return {"channel": "email", "delivered": True, "payload": notification}


class SMSChannel:
    def __init__(self, behavior: ChannelBehaviorController):
        self.behavior = behavior

    def send(self, notification: Dict[str, object]) -> Dict[str, object]:
        self.behavior.simulate_send("sms")
        return {"channel": "sms", "delivered": True, "payload": notification}


class WebSocketChannel:
    def __init__(self, behavior: ChannelBehaviorController):
        self.behavior = behavior

    def send(self, notification: Dict[str, object]) -> Dict[str, object]:
        self.behavior.simulate_send("websocket")
        return {"channel": "websocket", "delivered": True, "payload": notification}
