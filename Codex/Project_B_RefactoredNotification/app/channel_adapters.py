"""Async channel adapters used by the refactored project."""
from __future__ import annotations

import asyncio
from collections import defaultdict
from typing import Any, Dict, Iterable, Optional

from .config import Settings


class ChannelError(Exception):
    """Raised when adapters simulate a failure."""


class ChannelBehaviorRegistry:
    def __init__(self, settings: Settings):
        self.settings = settings
        self._overrides: Dict[str, Dict[str, Any]] = {}
        self._invocation_index = defaultdict(int)

    def configure(self, overrides: Optional[Dict[str, Dict[str, Any]]]) -> None:
        self._overrides = overrides or {}
        self._invocation_index.clear()

    def _behavior(self, channel: str) -> Dict[str, Any]:
        behavior = dict(
            latency_ms=self.settings.default_latency_ms.get(channel, 10.0),
            failure_pattern=self.settings.default_failure_patterns.get(channel, []),
        )
        if channel in self._overrides:
            behavior.update(self._overrides[channel])
        return behavior

    async def simulate(self, channel: str) -> None:
        behavior = self._behavior(channel)
        await asyncio.sleep(float(behavior.get("latency_ms", 5.0)) / 1000.0)
        pattern: Iterable[str] = behavior.get("failure_pattern", []) or []
        idx = self._invocation_index[channel]
        self._invocation_index[channel] += 1
        outcome = None
        if idx < len(pattern):
            outcome = pattern[idx]
        if outcome and outcome != "recover":
            raise ChannelError(f"{channel} failed with outcome '{outcome}'")


class BaseChannelAdapter:
    def __init__(self, channel_name: str, registry: ChannelBehaviorRegistry):
        self.channel = channel_name
        self.registry = registry

    async def send(self, message: Dict[str, Any]) -> Dict[str, Any]:
        await self.registry.simulate(self.channel)
        return {"channel": self.channel, "delivered": True, "message": message}


class EmailAdapter(BaseChannelAdapter):
    def __init__(self, registry: ChannelBehaviorRegistry):
        super().__init__("email", registry)


class SMSAdapter(BaseChannelAdapter):
    def __init__(self, registry: ChannelBehaviorRegistry):
        super().__init__("sms", registry)


class WebSocketAdapter(BaseChannelAdapter):
    def __init__(self, registry: ChannelBehaviorRegistry):
        super().__init__("websocket", registry)
