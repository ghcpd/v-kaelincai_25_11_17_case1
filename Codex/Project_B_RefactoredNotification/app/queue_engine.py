"""In-memory queue engine mimicking Redis Stream semantics."""
from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class QueueMessage:
    notification_id: str
    user_id: str
    channels: List[str]
    payload: Dict[str, Any]
    metadata: Dict[str, Any]
    enqueued_at: float = field(default_factory=time.perf_counter)
    attempts: int = 0


class DeduplicationCache:
    """Simple TTL-based in-memory deduplication store."""

    def __init__(self, ttl_seconds: float):
        self.ttl_seconds = ttl_seconds
        self._entries: Dict[str, float] = {}

    def is_duplicate(self, notification_id: str) -> bool:
        now = time.perf_counter()
        expiry = self._entries.get(notification_id)
        if expiry and expiry > now:
            return True
        self._entries[notification_id] = now + self.ttl_seconds
        return False

    def hydrate(self, notification_ids: List[str]) -> None:
        now = time.perf_counter()
        for notification_id in notification_ids:
            self._entries[notification_id] = now + self.ttl_seconds


class MockRedisStream:
    def __init__(self):
        self._queue: asyncio.Queue[QueueMessage] = asyncio.Queue()
        self.dead_letter: List[Dict[str, Any]] = []
        self.depth_timeline: List[int] = []

    async def publish(self, message: QueueMessage) -> None:
        await self._queue.put(message)
        self.depth_timeline.append(self._queue.qsize())

    async def pop(self) -> QueueMessage:
        message = await self._queue.get()
        self.depth_timeline.append(self._queue.qsize())
        return message

    def qsize(self) -> int:
        return self._queue.qsize()

    def record_dead_letter(self, message: QueueMessage, reason: str) -> None:
        self.dead_letter.append(
            {
                "notification_id": message.notification_id,
                "attempts": message.attempts,
                "reason": reason,
                "channels": message.channels,
                "metadata": message.metadata,
            }
        )

    def render_depth_graph(self) -> str:
        if not self.depth_timeline:
            return ""
        max_depth = max(self.depth_timeline) or 1
        normalized = [int((value / max_depth) * 20) if max_depth else 1 for value in self.depth_timeline]
        return "|".join("#" * max(1, value) for value in normalized)
