import time
import random

# simulates sending SMS

def send_sms(payload: dict):
    if not isinstance(payload, dict) or 'text' not in payload:
        raise ValueError('Invalid sms payload')
    simulated_latency = random.uniform(0.1, 0.8)
    time.sleep(simulated_latency)
    if random.random() < 0.05:
        raise RuntimeError('SMS provider error (simulated)')
    return True
