import asyncio
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from .message_router import MessageRouter


@dataclass
class NotificationMessage:
    notification_id: str
    action: str
    user_id: str
    channel: str
    payload: Dict[str, Any]
    metadata: Dict[str, Any]
    simulation: Dict[str, Any]
    enqueue_time: float = field(default_factory=time.time)
    attempts: int = 0
    max_attempts: int = 3


class NotificationService:
    def __init__(
        self,
        router: Optional[MessageRouter] = None,
        concurrency: int = 4,
        retry_delay: float = 0.05,
        dedup_ttl: float = 60.0,
    ):
        self.router = router or MessageRouter(logger=self._log_event)
        self.concurrency = concurrency
        self.retry_delay = retry_delay
        self.dedup_ttl = dedup_ttl
        self.queue: asyncio.Queue = asyncio.Queue()
        self.dead_letter: List[Dict[str, Any]] = []
        self.event_log: List[str] = []
        self.metrics: List[Dict[str, Any]] = []
        self.consumers: List[asyncio.Task] = []
        self._seen_notifications: Dict[str, float] = {}
        self._stop_event = asyncio.Event()

    async def start(self) -> None:
        for worker_id in range(self.concurrency):
            task = asyncio.create_task(self._consumer(worker_id))
            self.consumers.append(task)
        self.event_log.append(f"service:start:consumers={self.concurrency}")

    async def stop(self) -> None:
        self._stop_event.set()
        for task in self.consumers:
            task.cancel()
        await asyncio.gather(*self.consumers, return_exceptions=True)
        self.event_log.append("service:stopped")

    async def send_notification(self, request: Dict[str, Any]) -> Dict[str, Any]:
        normalized = self._normalize_request(request)
        notification_id = normalized.notification_id
        if self._is_duplicate(notification_id):
            self.event_log.append(f"dedup:{notification_id}")
            return {"status": "duplicate", "notification_id": notification_id}
        await self.queue.put(normalized)
        self.event_log.append(f"enqueue:{notification_id}:{normalized.channel}")
        return {"status": "queued", "notification_id": notification_id}

    async def _consumer(self, worker_id: int) -> None:
        self.event_log.append(f"consumer:{worker_id}:started")
        while not self._stop_event.is_set():
            try:
                message: NotificationMessage = await asyncio.wait_for(
                    self.queue.get(), timeout=0.5
                )
            except asyncio.TimeoutError:
                continue
            queue_latency = (time.time() - message.enqueue_time) * 1000.0
            processing_started = time.time()
            try:
                await self.router.route(message)
                processing_latency = (time.time() - processing_started) * 1000.0
                self.metrics.append(
                    {
                        "notification_id": message.notification_id,
                        "queue_latency_ms": queue_latency,
                        "processing_latency_ms": processing_latency,
                        "end_to_end_latency_ms": (time.time() - message.enqueue_time) * 1000.0,
                        "retries": message.attempts,
                        "status": "success",
                    }
                )
                self.event_log.append(
                    f"consumer:{worker_id}:delivered:{message.notification_id}"
                )
            except Exception as exc:  # pragma: no cover - reliability path
                message.attempts += 1
                if message.attempts >= message.max_attempts:
                    self.dead_letter.append(
                        {
                            "notification_id": message.notification_id,
                            "reason": str(exc),
                            "attempts": message.attempts,
                        }
                    )
                    self.metrics.append(
                        {
                            "notification_id": message.notification_id,
                            "queue_latency_ms": queue_latency,
                            "processing_latency_ms": (time.time() - processing_started) * 1000.0,
                            "end_to_end_latency_ms": (time.time() - message.enqueue_time)
                            * 1000.0,
                            "retries": message.attempts,
                            "status": "failed",
                        }
                    )
                    self.event_log.append(f"dlq:{message.notification_id}:{exc}")
                else:
                    await asyncio.sleep(self.retry_delay)
                    await self.queue.put(message)
                    self.event_log.append(
                        f"consumer:{worker_id}:retry:{message.notification_id}:{message.attempts}"
                    )
            finally:
                self.queue.task_done()

    def _normalize_request(self, request: Dict[str, Any]) -> NotificationMessage:
        required = ["action", "user_id", "channel", "payload"]
        for key in required:
            if key not in request:
                raise ValueError(f"Missing required field {key}")
        payload = request["payload"]
        if not isinstance(payload, dict):
            raise ValueError("Payload must be a dictionary")
        metadata = request.get("metadata", {})
        channel = request["channel"]
        simulation = request.get("simulation", {}).get(channel, {})
        return NotificationMessage(
            notification_id=request.get(
                "notification_id", f"async_{int(time.time() * 1000)}"
            ),
            action=request["action"],
            user_id=request["user_id"],
            channel=channel,
            payload=payload,
            metadata=metadata,
            simulation=simulation or {},
            max_attempts=request.get("max_attempts", 3),
        )

    def _is_duplicate(self, notification_id: str) -> bool:
        now = time.time()
        expiration = now - self.dedup_ttl
        self._seen_notifications = {
            nid: timestamp
            for nid, timestamp in self._seen_notifications.items()
            if timestamp >= expiration
        }
        if notification_id in self._seen_notifications:
            return True
        self._seen_notifications[notification_id] = now
        return False

    def _log_event(self, message: str) -> None:
        self.event_log.append(message)

    def summary(self) -> Dict[str, Any]:
        return {
            "processed": len(self.metrics),
            "dead_letter": len(self.dead_letter),
            "duplicates": sum(1 for event in self.event_log if event.startswith("dedup")),
            "metrics": self.metrics,
            "events": self.event_log,
        }
