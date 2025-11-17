import requests
import time
import json
import os

BASE_URL = os.environ.get('BASE_URL', 'http://127.0.0.1:8000')

TESTS_DIR = os.path.dirname(__file__)


def post_notification(payload):
    start = time.time()
    r = requests.post(f"{BASE_URL}/send", json=payload)
    latency = (time.time() - start) * 1000  # ms
    return r, latency


def test_basic_email_delivery():
    payload = {"action": "send_notification", "user_id": "u1", "channel": "email", "payload": {"subject": "Hello", "text": "World"}}
    r, latency = post_notification(payload)
    assert r.status_code == 200
    data = r.json()
    assert data['status'] in ('delivered', 'failed')
    assert 'notification_id' in data


def test_missing_fields():
    payload = {"action": "send_notification", "user_id": "u1"}
    r, latency = post_notification(payload)
    assert r.status_code == 400


def test_sms_delivery():
    payload = {"action": "send_notification", "user_id": "u2", "channel": "sms", "payload": {"text": "Hi"}}
    r, latency = post_notification(payload)
    assert r.status_code == 200


def test_websocket_delivery():
    payload = {"action": "send_notification", "user_id": "u3", "channel": "websocket", "payload": {"event": "ping"}}
    r, latency = post_notification(payload)
    assert r.status_code == 200


if __name__ == '__main__':
    print('Run with pytest to execute tests')
