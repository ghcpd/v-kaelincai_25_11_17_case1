"""Baseline synchronous notification orchestration."""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, validator

from .channel_adapters import (
    ChannelBehaviorController,
    ChannelSendError,
    EmailChannel,
    SMSChannel,
    WebSocketChannel,
)
from .config import Settings, get_settings


class NotificationRequest(BaseModel):
    action: str
    notification_id: str = Field(..., alias="notification_id")
    user_id: str
    channels: List[str]
    payload: Dict[str, object]
    metadata: Dict[str, object] = Field(default_factory=dict)

    @validator("action")
    def validate_action(cls, value: str) -> str:
        if value != "send_notification":
            raise ValueError("Unsupported action")
        return value

    @validator("channels")
    def validate_channels(cls, value: List[str]) -> List[str]:
        if not value:
            raise ValueError("At least one channel is required")
        return value


@dataclass
class QueueSimulation:
    """Tracks queue depth for ASCII visualization."""

    depth: int = 0
    timeline: List[int] = field(default_factory=list)

    def configure(self, initial_depth: int) -> None:
        self.depth = max(0, int(initial_depth))
        self.timeline = [self.depth]

    def enqueue(self) -> None:
        self.depth += 1
        self.timeline.append(self.depth)

    def dequeue(self) -> None:
        self.depth = max(0, self.depth - 1)
        self.timeline.append(self.depth)

    def render(self) -> str:
        if not self.timeline:
            return ""
        max_depth = max(self.timeline) or 1
        normalized = [int((value / max_depth) * 20) if max_depth else 0 for value in self.timeline]
        return "|".join("#" * max(1, n) for n in normalized)


class NotificationController:
    """Synchronous orchestration without retries or deduplication."""

    def __init__(self, settings: Optional[Settings] = None):
        self.settings = settings or get_settings()
        self.behavior = ChannelBehaviorController(self.settings)
        self.queue = QueueSimulation()
        self.event_log: List[str] = []
        self.adapters = {
            "email": EmailChannel(self.behavior),
            "sms": SMSChannel(self.behavior),
            "websocket": WebSocketChannel(self.behavior),
        }

    def configure_scenario(
        self,
        *,
        channel_overrides: Optional[Dict[str, Dict[str, object]]] = None,
        initial_queue_depth: int = 0,
    ) -> None:
        self.behavior.configure(channel_overrides)
        self.queue.configure(initial_queue_depth)
        self.event_log.clear()
        self._log(f"Configured scenario with queue depth {initial_queue_depth}")

    def _log(self, message: str) -> None:
        ts = datetime.utcnow().isoformat()
        self.event_log.append(f"[{ts}] {message}")

    def _validate(self, payload: Dict[str, object]) -> NotificationRequest:
        start = time.perf_counter()
        try:
            request = NotificationRequest.parse_obj(payload)
        except Exception as exc:  # pragma: no cover - FastAPI handles detail formatting
            raise HTTPException(status_code=400, detail=str(exc))
        elapsed = (time.perf_counter() - start) * 1000
        if elapsed > self.settings.validation_timeout_ms:
            self._log(f"Validation slow path {elapsed:.2f}ms for id {payload.get('notification_id')}")
        return request

    def handle(self, payload: Dict[str, object]) -> Dict[str, object]:
        request = self._validate(payload)
        start = time.perf_counter()
        self.queue.enqueue()

        delivery_results: List[Dict[str, object]] = []
        for channel in request.channels:
            adapter = self.adapters.get(channel)
            if not adapter:
                raise HTTPException(status_code=400, detail=f"Unsupported channel {channel}")
            channel_start = time.perf_counter()
            try:
                result = adapter.send(
                    {
                        "notification_id": request.notification_id,
                        "user_id": request.user_id,
                        "payload": request.payload,
                        "metadata": request.metadata,
                    }
                )
            except ChannelSendError as exc:
                self.queue.dequeue()
                self._log(f"Channel {channel} failed for {request.notification_id}: {exc}")
                raise HTTPException(status_code=502, detail=str(exc)) from exc
            delivery_ms = (time.perf_counter() - channel_start) * 1000
            delivery_results.append({**result, "latency_ms": delivery_ms})
            self._log(f"Channel {channel} delivered id={request.notification_id} in {delivery_ms:.2f}ms")

        processing_latency_ms = (time.perf_counter() - start) * 1000
        self.queue.dequeue()
        response = {
            "status": "delivered",
            "notification_id": request.notification_id,
            "queue_latency_ms": 0.0,
            "processing_latency_ms": processing_latency_ms,
            "end_to_end_latency_ms": processing_latency_ms,
            "results": delivery_results,
            "timestamp": datetime.utcnow().isoformat(),
            "queue_timeline": self.queue.timeline[:],
        }
        self._log(
            f"Completed id={request.notification_id} in {processing_latency_ms:.2f}ms "
            f"(timeline {self.queue.render()})"
        )
        return response


def create_app(settings: Optional[Settings] = None) -> FastAPI:
    controller = NotificationController(settings)
    app = FastAPI(title="Baseline Notification API", version="1.0.0")

    @app.post("/notifications")
    def send_notification(request: NotificationRequest) -> Dict[str, object]:
        payload = request.dict(by_alias=True)
        return controller.handle(payload)

    app.state.controller = controller
    return app
