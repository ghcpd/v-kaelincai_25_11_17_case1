import pytest

from notification_service import BaselineNotificationController, ChannelSendError


def make_request(channel="email", status="queued"):
    return {
        "action": "send_notification",
        "user_id": "user_sync",
        "channel": channel,
        "payload": {"message": "baseline test"},
        "notification_id": "baseline_id",
    }


def test_missing_required_fields():
    controller = BaselineNotificationController()
    with pytest.raises(ValueError):
        controller.dispatch({"action": "send_notification"})


def test_invalid_payload_type():
    controller = BaselineNotificationController()
    payload = make_request()
    payload["payload"] = "not-a-dict"
    with pytest.raises(ValueError):
        controller.dispatch(payload)


def test_channel_forwarding_logs_event():
    controller = BaselineNotificationController()
    payload = make_request(channel="sms")
    result = controller.dispatch(payload)
    assert result["notification_id"] == "baseline_id"
    assert result["status"] == "queued"
    assert controller.recent_events()


def test_channel_failure_propagates():
    controller = BaselineNotificationController()
    payload = make_request()
    payload["simulation"] = {"email": {"fail": True}}
    with pytest.raises(ChannelSendError):
        controller.dispatch(payload)
