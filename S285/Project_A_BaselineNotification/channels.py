import time
import random

# Mock synchronous channel senders

def send_email(user_id, payload):
    # Simulate latency
    time.sleep(0.02)
    return {'status': 'sent', 'channel': 'email'}


def send_sms(user_id, payload):
    time.sleep(0.01)
    return {'status': 'sent', 'channel': 'sms'}


def send_ws(user_id, payload):
    time.sleep(0.005)
    return {'status': 'sent', 'channel': 'websocket'}
