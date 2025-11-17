"""API layer for the refactored project."""
from __future__ import annotations

from dataclasses import asdict
from datetime import datetime
from typing import Dict, List, Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, validator

from .channel_adapters import ChannelBehaviorRegistry
from .config import Settings, get_settings
from .queue_engine import DeduplicationCache, MockRedisStream, QueueMessage
from .router import MessageRouter


class NotificationRequest(BaseModel):
    action: str
    notification_id: str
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


class NotificationService:
    def __init__(self, settings: Optional[Settings] = None):
        self.settings = settings or get_settings()
        self.behavior = ChannelBehaviorRegistry(self.settings)
        self.queue = MockRedisStream()
        self.router = MessageRouter(self.queue, self.behavior, self.settings)
        self.dedup_cache = DeduplicationCache(self.settings.dedup_window_seconds)

    async def start(self) -> None:
        await self.router.start()

    async def stop(self) -> None:
        await self.router.stop()

    def configure_scenario(
        self,
        *,
        channel_overrides: Optional[Dict[str, Dict[str, object]]] = None,
        initial_queue_depth: int = 0,
        cached_duplicates: Optional[List[str]] = None,
    ) -> None:
        self.behavior.configure(channel_overrides)
        self.queue.depth_timeline = [initial_queue_depth]
        self.dedup_cache = DeduplicationCache(self.settings.dedup_window_seconds)
        if cached_duplicates:
            self.dedup_cache.hydrate(cached_duplicates)

    async def enqueue(self, request: NotificationRequest) -> Dict[str, object]:
        if self.dedup_cache.is_duplicate(request.notification_id):
            return {
                "status": "duplicate",
                "notification_id": request.notification_id,
                "timestamp": datetime.utcnow().isoformat(),
            }

        message = QueueMessage(
            notification_id=request.notification_id,
            user_id=request.user_id,
            channels=request.channels,
            payload=request.payload,
            metadata=request.metadata,
        )
        await self.queue.publish(message)
        return {
            "status": "queued",
            "notification_id": request.notification_id,
            "queued_at": datetime.utcnow().isoformat(),
            "queue_depth": self.queue.qsize(),
        }


def create_app(settings: Optional[Settings] = None) -> FastAPI:
    service = NotificationService(settings)
    app = FastAPI(title="Refactored Notification API", version="2.0.0")

    @app.on_event("startup")
    async def _startup() -> None:
        await service.start()

    @app.on_event("shutdown")
    async def _shutdown() -> None:
        await service.stop()

    @app.post("/notifications")
    async def enqueue_notification(request: NotificationRequest) -> Dict[str, object]:
        return await service.enqueue(request)

    app.state.service = service
    return app
