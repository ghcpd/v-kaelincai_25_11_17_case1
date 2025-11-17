import asyncio
import pytest

from app.notification_service import NotificationRequest, NotificationService


@pytest.mark.asyncio
async def test_deduplication_blocks_duplicates():
    service = NotificationService()
    await service.start()
    try:
        request = NotificationRequest(
            action="send_notification",
            notification_id="u_dup",
            user_id="user",
            channels=["email"],
            payload={"subject": "A"},
            metadata={},
        )
        result_first = await service.enqueue(request)
        result_second = await service.enqueue(request)
        assert result_first["status"] == "queued"
        assert result_second["status"] == "duplicate"
    finally:
        await service.stop()


@pytest.mark.asyncio
async def test_retry_logic_and_dead_letter():
    service = NotificationService()
    service.configure_scenario(channel_overrides={"email": {"failure_pattern": ["timeout", "timeout", "timeout", "timeout"]}})
    await service.start()
    try:
        request = NotificationRequest(
            action="send_notification",
            notification_id="retry_case",
            user_id="u",
            channels=["email"],
            payload={"subject": "retry"},
            metadata={},
        )
        await service.enqueue(request)
        await asyncio.sleep(0.5)
        assert service.queue.dead_letter, "Message should be routed to dead-letter queue"
        assert service.queue.dead_letter[0]["notification_id"] == "retry_case"
    finally:
        await service.stop()


@pytest.mark.asyncio
async def test_channel_routing_records_metrics():
    service = NotificationService()
    service.configure_scenario(channel_overrides={"email": {"latency_ms": 1}})
    await service.start()
    try:
        request = NotificationRequest(
            action="send_notification",
            notification_id="route_case",
            user_id="u",
            channels=["email", "sms"],
            payload={"subject": "route"},
            metadata={},
        )
        await service.enqueue(request)
        await asyncio.sleep(0.2)
        assert any(m.notification_id == "route_case" for m in service.router.processed)
    finally:
        await service.stop()
