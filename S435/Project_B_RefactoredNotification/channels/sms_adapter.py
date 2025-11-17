import asyncio
import random

class SMSAdapter:
    def __init__(self, latency_range=(0.005, 0.02), fail_rate=0.02):
        self.latency_range = latency_range
        self.fail_rate = fail_rate

    async def send(self, message: dict):
        payload = message.get('payload')
        if not isinstance(payload, dict) or 'text' not in payload:
            raise ValueError('Invalid sms payload')
        await asyncio.sleep(random.uniform(*self.latency_range))
        if random.random() < self.fail_rate:
            raise RuntimeError('Simulated SMS provider error')
        return True
