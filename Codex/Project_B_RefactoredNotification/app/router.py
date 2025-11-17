"""Asynchronous consumer and routing layer."""
from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List

from .channel_adapters import ChannelBehaviorRegistry, ChannelError, EmailAdapter, SMSAdapter, WebSocketAdapter
from .config import Settings
from .queue_engine import MockRedisStream, QueueMessage


@dataclass
class DeliveryMetrics:
    notification_id: str
    queue_latency_ms: float
    processing_latency_ms: float
    retries: int
    status: str
    channels: List[str]
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())


class MessageRouter:
    def __init__(self, queue: MockRedisStream, behavior: ChannelBehaviorRegistry, settings: Settings):
        self.queue = queue
        self.behavior = behavior
        self.settings = settings
        self.adapters = {
            "email": EmailAdapter(behavior),
            "sms": SMSAdapter(behavior),
            "websocket": WebSocketAdapter(behavior),
        }
        self._tasks: List[asyncio.Task] = []
        self._running = False
        self.processed: List[DeliveryMetrics] = []

    async def start(self) -> None:
        if self._running:
            return
        self._running = True
        for _ in range(self.settings.num_consumers):
            task = asyncio.create_task(self._consumer_loop())
            self._tasks.append(task)

    async def stop(self) -> None:
        self._running = False
        for task in self._tasks:
            task.cancel()
        if self._tasks:
            await asyncio.gather(*self._tasks, return_exceptions=True)
        self._tasks.clear()

    async def _consumer_loop(self) -> None:
        while True:
            try:
                message = await self.queue.pop()
            except asyncio.CancelledError:
                break
            await self._process_message(message)

    async def _process_message(self, message: QueueMessage) -> None:
        queue_latency = (time.perf_counter() - message.enqueued_at) * 1000
        attempt_processing_start = time.perf_counter()
        status = "success"

        for channel in message.channels:
            adapter = self.adapters.get(channel)
            if not adapter:
                status = "error"
                continue
            try:
                await adapter.send(
                    {
                        "notification_id": message.notification_id,
                        "user_id": message.user_id,
                        "payload": message.payload,
                        "metadata": message.metadata,
                    }
                )
            except ChannelError as exc:
                message.attempts += 1
                if message.attempts > self.settings.max_retries:
                    self.queue.record_dead_letter(message, reason=str(exc))
                    status = "dead_letter"
                    break
                status = "retrying"
                await asyncio.sleep(self.settings.retry_backoff_ms / 1000.0)
                message.enqueued_at = time.perf_counter()
                await self.queue.publish(message)
                return

        processing_latency = (time.perf_counter() - attempt_processing_start) * 1000
        self.processed.append(
            DeliveryMetrics(
                notification_id=message.notification_id,
                queue_latency_ms=queue_latency,
                processing_latency_ms=processing_latency,
                retries=message.attempts,
                status=status,
                channels=message.channels,
            )
        )
