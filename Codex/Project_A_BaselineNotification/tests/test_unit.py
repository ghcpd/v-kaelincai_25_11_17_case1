from fastapi.testclient import TestClient
from app.notification_system import create_app


def _build_client():
    app = create_app()
    return app, TestClient(app)


def test_missing_channel_validation():
    app, client = _build_client()
    payload = {
        "action": "send_notification",
        "notification_id": "unit_missing",
        "user_id": "u1",
        "channels": [],
        "payload": {"subject": "x"},
        "metadata": {},
    }
    response = client.post("/notifications", json=payload)
    assert response.status_code == 422


def test_successful_multi_channel_delivery():
    app, client = _build_client()
    controller = app.state.controller
    controller.configure_scenario(initial_queue_depth=1)
    payload = {
        "action": "send_notification",
        "notification_id": "unit_multi",
        "user_id": "u1",
        "channels": ["email", "sms"],
        "payload": {"subject": "X", "text": "Y"},
        "metadata": {"priority": "high"},
    }
    response = client.post("/notifications", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["notification_id"] == "unit_multi"
    assert len(data["results"]) == 2
    assert data["status"] == "delivered"


def test_channel_failure_bubbles_up():
    app, client = _build_client()
    controller = app.state.controller
    controller.configure_scenario(
        channel_overrides={"email": {"failure_pattern": ["timeout"]}},
        initial_queue_depth=1,
    )
    payload = {
        "action": "send_notification",
        "notification_id": "unit_fail",
        "user_id": "u1",
        "channels": ["email"],
        "payload": {"subject": "X", "text": "Y"},
        "metadata": {"priority": "low"},
    }
    response = client.post("/notifications", json=payload)
    assert response.status_code == 502
