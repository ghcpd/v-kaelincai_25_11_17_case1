import asyncio
import pytest

from channel_adapters.base import ChannelDeliveryError
from channel_adapters.email_adapter import EmailAsyncAdapter
from channel_adapters.sms_adapter import SMSAsyncAdapter
from services.notification_service import NotificationService


def _run_async(coro):
    return asyncio.run(coro)


def make_request(channel="email", notification_id="test-id"):
    return {
        "action": "send_notification",
        "user_id": "async_user",
        "channel": channel,
        "notification_id": notification_id,
        "payload": {"subject": "hi", "text": "body"},
    }


def test_deduplication_prevents_requeue():
    async def scenario():
        service = NotificationService(concurrency=1)
        await service.start()
        await service.send_notification(make_request(notification_id="dup-id"))
        duplicate = await service.send_notification(make_request(notification_id="dup-id"))
        await asyncio.sleep(0.1)
        await service.stop()
        assert duplicate["status"] == "duplicate"
        assert any(ev.startswith("dedup:dup-id") for ev in service.event_log)

    _run_async(scenario())


def test_retry_policy_moves_to_dead_letter():
    async def scenario():
        service = NotificationService(concurrency=1, retry_delay=0.01)
        await service.start()
        await service.send_notification(
            {
                **make_request(channel="sms", notification_id="retry-id"),
                "payload": {"text": "retry"},
                "simulation": {"sms": {"fail": True}},
                "max_attempts": 2,
            }
        )
        await asyncio.sleep(0.2)
        await service.stop()
        assert any(dlq["notification_id"] == "retry-id" for dlq in service.dead_letter)

    _run_async(scenario())


def test_message_routing_logs_adapter_delivery():
    async def scenario():
        service = NotificationService(concurrency=1)
        await service.start()
        await service.send_notification(make_request(channel="websocket"))
        await asyncio.sleep(0.1)
        await service.stop()
        assert any("websocket" in event for event in service.event_log)

    _run_async(scenario())


def test_email_adapter_rejects_missing_body():
    adapter = EmailAsyncAdapter("email")
    with pytest.raises(ChannelDeliveryError):
        _run_async(
            adapter.send(
                "test",
                {"subject": "ok"},
                {},
                {"delay_ms": 0},
            )
        )


def test_sms_adapter_accepts_text_payload():
    adapter = SMSAsyncAdapter("sms")
    _run_async(
        adapter.send(
            "test",
            {"text": "ok"},
            {},
            {"delay_ms": 0},
        )
    )
