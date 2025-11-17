import time
import random

# simulates sending email with variable latency

def send_email(payload: dict):
    # payload expected to have subject and text
    if not isinstance(payload, dict) or 'subject' not in payload:
        raise ValueError('Invalid email payload')
    # simulate latency
    simulated_latency = random.uniform(0.2, 1.5)  # seconds
    time.sleep(simulated_latency)
    # occasionally fail
    if random.random() < 0.02:
        raise RuntimeError('SMTP server error (simulated)')
    return True
